#include "loaders/tftd_music_synth.h"
#include "loaders/tftd_orchestra.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <limits>
#include <unordered_map>

namespace tftd {

namespace {

constexpr int kRate = 44100;
constexpr int kBlock = 64;
constexpr float kPi = 3.14159265358979323846f;
constexpr float kTwoPi = 6.28318530717958647692f;
constexpr float kLimiterCeiling = 0.89125094f; // -1.0 dBFS

inline float flush_denormal(float x) {
    return (std::fabs(x) < 1.0e-18f) ? 0.0f : x;
}

inline float sanitize(float x) {
    return std::isfinite(x) ? x : 0.0f;
}

inline float clampf(float x, float lo, float hi) {
    return std::max(lo, std::min(hi, x));
}

inline float midi_to_hz(float midi) {
    return 440.0f * std::pow(2.0f, (midi - 69.0f) * (1.0f / 12.0f));
}

inline float vel_to_amp(uint8_t vel) {
    const float v = clampf(static_cast<float>(vel) * (1.0f / 127.0f), 0.0f, 1.0f);
    return 0.14f + 0.86f * v * v;
}

// Fast deterministic PRNG (xorshift32).
class Rng {
public:
    explicit Rng(uint32_t seed) : state_(seed ? seed : 0x9E3779B9u) {}

    uint32_t next_u32() {
        uint32_t x = state_;
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        state_ = x;
        return x;
    }

    float next_f01() {
        return static_cast<float>(next_u32() >> 8) * (1.0f / 16777216.0f);
    }

    float next_sym() {
        return next_f01() * 2.0f - 1.0f;
    }

private:
    uint32_t state_;
};

inline uint32_t mix_seed(uint32_t a, uint32_t b) {
    uint32_t x = a ^ (b * 0x9E3779B9u + 0x85EBCA6Bu);
    x ^= x >> 16;
    x *= 0x7FEB352Du;
    x ^= x >> 15;
    x *= 0x846CA68Bu;
    x ^= x >> 16;
    return x ? x : 1u;
}

// Band-limiting polynomial correction for saw/pulse discontinuities.
inline float poly_blep(float t, float dt) {
    if (t < dt) {
        const float u = t / dt;
        return u + u - u * u - 1.0f;
    }
    if (t > 1.0f - dt) {
        const float u = (t - 1.0f) / dt;
        return u * u + u + u + 1.0f;
    }
    return 0.0f;
}

inline float blep_saw(float phase, float dt) {
    return (2.0f * phase - 1.0f) - poly_blep(phase, dt);
}

inline float blep_pulse(float phase, float dt, float pw) {
    float v = (phase < pw) ? 1.0f : -1.0f;
    v += poly_blep(phase, dt);
    float p2 = phase - pw;
    if (p2 < 0.0f) p2 += 1.0f;
    v -= poly_blep(p2, dt);
    return v;
}

// Fast rotating quadrature oscillator; renormalized per block to avoid trig per sample.
struct Phasor {
    float re = 1.0f;
    float im = 0.0f;
    float cr = 1.0f;
    float ci = 0.0f;

    void set_freq(float hz, float fs) {
        const float w = kTwoPi * clampf(hz, 0.0f, 0.44f * fs) / fs;
        cr = std::cos(w);
        ci = std::sin(w);
    }

    void reset(float phase_rad = 0.0f) {
        re = std::cos(phase_rad);
        im = std::sin(phase_rad);
    }

    float step() {
        const float nr = re * cr - im * ci;
        const float ni = re * ci + im * cr;
        re = nr;
        im = ni;
        return im;
    }

    void renorm() {
        const float n2 = re * re + im * im;
        if (n2 > 1.0e-12f && std::isfinite(n2)) {
            const float inv = 1.0f / std::sqrt(n2);
            re *= inv;
            im *= inv;
        } else {
            re = 1.0f;
            im = 0.0f;
        }
    }
};

// One-pole parameter smoother preventing zipper noise on CC and pitch bend moves.
struct Smoother {
    float val = 0.0f;
    float target = 0.0f;
    float coeff = 0.01f;

    void set_time_ms(float ms, float fs) {
        const float s = std::max(1.0f, ms * 0.001f * fs);
        coeff = 1.0f - std::exp(-1.0f / s);
    }

    void snap(float v) {
        val = target = v;
    }

    float step() {
        val += coeff * (target - val);
        return val;
    }
};

// Topology-preserving zero-delay feedback SVF; remains stable under rapid cutoff sweeps.
struct Svf {
    float g = 0.1f;
    float k = 1.41421356f;
    float a1 = 0.0f, a2 = 0.0f, a3 = 0.0f;
    float ic1eq = 0.0f, ic2eq = 0.0f;

    void set_cutoff_q(float fc, float q, float fs) {
        const float f = clampf(fc, 15.0f, 0.43f * fs);
        g = std::tan(kPi * f / fs);
        k = 1.0f / std::max(0.5f, q);
        a1 = 1.0f / (1.0f + g * (g + k));
        a2 = g * a1;
        a3 = g * a2;
    }

    void reset() { ic1eq = ic2eq = 0.0f; }

    void flush() {
        ic1eq = flush_denormal(ic1eq);
        ic2eq = flush_denormal(ic2eq);
    }

    float lp(float v0) {
        const float v3 = v0 - ic2eq;
        const float v1 = a1 * ic1eq + a2 * v3;
        const float v2 = ic2eq + a2 * ic1eq + a3 * v3;
        ic1eq = 2.0f * v1 - ic1eq;
        ic2eq = 2.0f * v2 - ic2eq;
        return v2;
    }

    float bp(float v0) {
        const float v3 = v0 - ic2eq;
        const float v1 = a1 * ic1eq + a2 * v3;
        const float v2 = ic2eq + a2 * ic1eq + a3 * v3;
        ic1eq = 2.0f * v1 - ic1eq;
        ic2eq = 2.0f * v2 - ic2eq;
        return v1 * k;
    }

    float hp(float v0) {
        const float v3 = v0 - ic2eq;
        const float v1 = a1 * ic1eq + a2 * v3;
        const float v2 = ic2eq + a2 * ic1eq + a3 * v3;
        ic1eq = 2.0f * v1 - ic1eq;
        ic2eq = 2.0f * v2 - ic2eq;
        return v0 - k * v1 - v2;
    }
};

// Direct Form II Transposed biquad for fixed body resonances, HPF, and K-weighting.
struct Biquad {
    float b0 = 1.0f, b1 = 0.0f, b2 = 0.0f, a1 = 0.0f, a2 = 0.0f;
    float z1 = 0.0f, z2 = 0.0f;

    void reset() { z1 = z2 = 0.0f; }

    void flush() {
        z1 = flush_denormal(z1);
        z2 = flush_denormal(z2);
    }

    float process(float x) {
        const float y = b0 * x + z1;
        z1 = b1 * x - a1 * y + z2;
        z2 = b2 * x - a2 * y;
        return y;
    }

    void set_coeffs(float nb0, float nb1, float nb2, float na1, float na2) {
        b0 = nb0; b1 = nb1; b2 = nb2; a1 = na1; a2 = na2;
    }

    void set_hp(float fc, float q, float fs) {
        const float w0 = kTwoPi * clampf(fc, 10.0f, 0.44f * fs) / fs;
        const float cs = std::cos(w0);
        const float alpha = std::sin(w0) / (2.0f * q);
        const float inv = 1.0f / (1.0f + alpha);
        b0 = (1.0f + cs) * 0.5f * inv;
        b1 = -(1.0f + cs) * inv;
        b2 = b0;
        a1 = (-2.0f * cs) * inv;
        a2 = (1.0f - alpha) * inv;
    }

    void set_lp(float fc, float q, float fs) {
        const float w0 = kTwoPi * clampf(fc, 20.0f, 0.44f * fs) / fs;
        const float cs = std::cos(w0);
        const float alpha = std::sin(w0) / (2.0f * q);
        const float inv = 1.0f / (1.0f + alpha);
        b0 = (1.0f - cs) * 0.5f * inv;
        b1 = (1.0f - cs) * inv;
        b2 = b0;
        a1 = (-2.0f * cs) * inv;
        a2 = (1.0f - alpha) * inv;
    }

    void set_peak(float fc, float q, float gain_db, float fs) {
        const float A = std::pow(10.0f, gain_db / 40.0f);
        const float w0 = kTwoPi * clampf(fc, 20.0f, 0.44f * fs) / fs;
        const float cs = std::cos(w0);
        const float alpha = std::sin(w0) / (2.0f * q);
        const float inv = 1.0f / (1.0f + alpha / A);
        b0 = (1.0f + alpha * A) * inv;
        b1 = (-2.0f * cs) * inv;
        b2 = (1.0f - alpha * A) * inv;
        a1 = b1;
        a2 = (1.0f - alpha / A) * inv;
    }

    void set_low_shelf(float fc, float q, float gain_db, float fs) {
        const float A = std::pow(10.0f, gain_db / 40.0f);
        const float w0 = kTwoPi * clampf(fc, 20.0f, 0.44f * fs) / fs;
        const float cs = std::cos(w0);
        const float alpha = std::sin(w0) / (2.0f * q);
        const float sq = 2.0f * std::sqrt(A) * alpha;
        const float inv = 1.0f / ((A + 1.0f) + (A - 1.0f) * cs + sq);
        b0 = A * ((A + 1.0f) - (A - 1.0f) * cs + sq) * inv;
        b1 = 2.0f * A * ((A - 1.0f) - (A + 1.0f) * cs) * inv;
        b2 = A * ((A + 1.0f) - (A - 1.0f) * cs - sq) * inv;
        a1 = -2.0f * ((A - 1.0f) + (A + 1.0f) * cs) * inv;
        a2 = ((A + 1.0f) + (A - 1.0f) * cs - sq) * inv;
    }
};

struct OnePoleLp {
    float z = 0.0f;
    float a = 0.5f;

    void set_cutoff(float fc, float fs) {
        const float x = std::exp(-kTwoPi * clampf(fc, 5.0f, 0.45f * fs) / fs);
        a = x;
    }

    float process(float x) {
        z = (1.0f - a) * x + a * z;
        return z;
    }

    void flush() { z = flush_denormal(z); }
    void reset() { z = 0.0f; }
};

struct OnePoleHp {
    float x1 = 0.0f, y1 = 0.0f, r = 0.997f;

    void set_cutoff(float fc, float fs) {
        r = clampf(std::exp(-kTwoPi * fc / fs), 0.8f, 0.9999f);
    }

    float process(float x) {
        const float y = x - x1 + r * y1;
        x1 = x;
        y1 = y;
        return y;
    }

    void flush() { x1 = flush_denormal(x1); y1 = flush_denormal(y1); }
    void reset() { x1 = y1 = 0.0f; }
};

// Shared stereo body filter chain (4 cascaded biquads per channel).
struct StereoBodyEq {
    std::array<Biquad, 4> L{}, R{};

    void set_peak(int idx, float fc, float q, float db, float fs) {
        L[idx].set_peak(fc, q, db, fs);
        R[idx].set_peak(fc, q, db, fs);
    }

    void set_low_shelf(int idx, float fc, float q, float db, float fs) {
        L[idx].set_low_shelf(fc, q, db, fs);
        R[idx].set_low_shelf(fc, q, db, fs);
    }

    void set_lp(int idx, float fc, float q, float fs) {
        L[idx].set_lp(fc, q, fs);
        R[idx].set_lp(fc, q, fs);
    }

    void process(float &sl, float &sr) {
        for (int i = 0; i < 4; ++i) {
            sl = L[i].process(sl);
            sr = R[i].process(sr);
        }
    }

    void flush() {
        for (int i = 0; i < 4; ++i) {
            L[i].flush();
            R[i].flush();
        }
    }

    void reset() {
        for (int i = 0; i < 4; ++i) {
            L[i].reset();
            R[i].reset();
        }
    }
};

// -----------------------------------------------------------------------------
// 1. Bowed Strings (Ensemble 48, Cello 42, Contrabass 43, Violin 40)
// -----------------------------------------------------------------------------
class StringSection final : public IInstrument {
public:
    StringSection(InstrumentId id, int sr, uint32_t seed)
        : id_(id), fs_(static_cast<float>(sr)), rng_(seed) {
        bend_.set_time_ms(14.0f, fs_);
        mod_.set_time_ms(18.0f, fs_);

        switch (id_) {
            case InstrumentId::StringEnsemble:
                players_ = 5;
                base_detune_ = {-11.0f, -5.2f, 0.0f, 5.8f, 11.4f};
                pan_spread_ = {-0.65f, -0.32f, 0.0f, 0.34f, 0.68f};
                vib_base_hz_ = 5.2f;
                body_.set_low_shelf(0, 115.0f, 0.7f, 2.5f, fs_);
                body_.set_peak(1, 255.0f, 1.3f, 2.8f, fs_);
                body_.set_peak(2, 540.0f, 1.5f, 2.2f, fs_);
                body_.set_lp(3, 5600.0f, 0.7f, fs_);
                base_gain_ = 0.24f;
                break;
            case InstrumentId::Cello:
                players_ = 4;
                base_detune_ = {-8.5f, -2.8f, 3.6f, 9.2f};
                pan_spread_ = {-0.42f, -0.14f, 0.16f, 0.45f};
                vib_base_hz_ = 4.9f;
                body_.set_low_shelf(0, 98.0f, 0.7f, 4.2f, fs_);
                body_.set_peak(1, 210.0f, 1.4f, 3.6f, fs_);
                body_.set_peak(2, 490.0f, 1.6f, 2.0f, fs_);
                body_.set_lp(3, 4100.0f, 0.7f, fs_);
                base_gain_ = 0.28f;
                break;
            case InstrumentId::Contrabass:
                players_ = 3;
                base_detune_ = {-6.5f, 0.6f, 7.2f};
                pan_spread_ = {-0.30f, 0.0f, 0.30f};
                vib_base_hz_ = 4.0f;
                body_.set_low_shelf(0, 68.0f, 0.7f, 5.2f, fs_);
                body_.set_peak(1, 125.0f, 1.4f, 3.2f, fs_);
                body_.set_peak(2, 245.0f, 1.5f, 2.0f, fs_);
                body_.set_lp(3, 2500.0f, 0.7f, fs_);
                base_gain_ = 0.36f;
                break;
            default: // Violin
                players_ = 1;
                base_detune_ = {0.0f};
                pan_spread_ = {0.0f};
                vib_base_hz_ = 5.6f;
                body_.set_peak(0, 285.0f, 2.0f, 3.0f, fs_);
                body_.set_peak(1, 560.0f, 1.8f, 3.4f, fs_);
                body_.set_peak(2, 2550.0f, 1.6f, 2.2f, fs_);
                body_.set_lp(3, 6800.0f, 0.7f, fs_);
                base_gain_ = 0.34f;
                break;
        }
        bow_bp_.set_cutoff_q((id_ == InstrumentId::Contrabass) ? 1400.0f :
                             (id_ == InstrumentId::Cello) ? 2000.0f : 2800.0f, 1.4f, fs_);
        last_on_time_.fill(-10.0);
    }

    void note_on(uint8_t note, uint8_t velocity) override {
        const float amp = vel_to_amp(velocity);
        const double now = static_cast<double>(sample_pos_) / static_cast<double>(fs_);
        const double dt_same = now - last_on_time_[note];
        last_on_time_[note] = now;
        const bool tremolo = (dt_same > 0.0 && dt_same < 0.19);

        // Reuse the sounding voice on the same pitch to emulate bow reversal without pops.
        Voice *v = nullptr;
        for (auto &cand : voices_) {
            if (cand.active && cand.note == note) {
                v = &cand;
                break;
            }
        }
        if (!v) {
            v = allocate_voice();
        }

        const bool is_rebow = v->active && v->note == note;
        v->active = true;
        v->note = note;
        v->vel_amp = amp;
        v->vel_norm = static_cast<float>(velocity) * (1.0f / 127.0f);
        v->held = true;
        v->age = 0;
        v->tremolo = tremolo;
        v->bow_accent = tremolo ? 1.0f : (0.45f + 0.55f * v->vel_norm);

        // Short repeated notes get a crisp spiccato/tremolo attack; isolated notes swell smoothly.
        const float atk_ms = tremolo
            ? (13.0f + (1.0f - v->vel_norm) * 9.0f)
            : (30.0f + (1.0f - v->vel_norm) * 95.0f);
        const float rel_ms = tremolo
            ? 190.0f
            : ((id_ == InstrumentId::Contrabass) ? 380.0f : 310.0f);
        v->atk_inc = 1.0f / std::max(8.0f, atk_ms * 0.001f * fs_);
        v->rel_mul = std::exp(-1.0f / std::max(16.0f, rel_ms * 0.001f * fs_));
        if (!is_rebow) {
            v->env = 0.0f;
            v->stage = EnvStage::Attack;
            for (int p = 0; p < players_; ++p) {
                v->phase[p] = rng_.next_f01();
                v->detune_cents[p] = base_detune_[p] + rng_.next_sym() * 2.2f;
                v->drift[p] = rng_.next_sym() * 2.0f;
                v->drift_target[p] = rng_.next_sym() * 3.5f;
                v->drift_cnt[p] = 2000 + static_cast<int>(rng_.next_f01() * 18000.0f);
                v->vib[p].set_freq(vib_base_hz_ * (0.91f + 0.18f * rng_.next_f01()), fs_);
                v->vib[p].reset(rng_.next_f01() * kTwoPi);
            }
            v->filt.reset();
        } else {
            v->stage = EnvStage::Attack;
            v->env = std::max(v->env * 0.55f, 0.08f);
        }
        v->norm_gain = 1.0f / std::sqrt(static_cast<float>(players_));
    }

    void note_off(uint8_t note) override {
        for (auto &v : voices_) {
            if (v.active && v.note == note && v.held) {
                v.held = false;
                v.stage = EnvStage::Release;
            }
        }
    }

    void set_pitch_bend(float semitones) override { bend_.target = semitones; }
    void set_modulation(float amount01) override { mod_.target = clampf(amount01, 0.0f, 1.0f); }

    bool is_active() const override {
        for (const auto &v : voices_) {
            if (v.active) return true;
        }
        return false;
    }

    void reset() override {
        for (auto &v : voices_) v = Voice{};
        body_.reset();
        bow_bp_.reset();
        sample_pos_ = 0;
        last_on_time_.fill(-10.0);
    }

    void render(float *left, float *right, int frames) override {
        if (!is_active()) {
            sample_pos_ += frames;
            return;
        }

        const float vib_scale = (id_ == InstrumentId::Contrabass) ? 14.0f :
                                (id_ == InstrumentId::Violin) ? 20.0f : 12.0f;
        const float max_fc = (id_ == InstrumentId::Contrabass) ? 1800.0f :
                             (id_ == InstrumentId::Cello) ? 3200.0f :
                             (id_ == InstrumentId::Violin) ? 5800.0f : 4400.0f;

        std::array<float, kBlock> tmp_l{};
        std::array<float, kBlock> tmp_r{};

        int offset = 0;
        while (offset < frames) {
            const int n = std::min(kBlock, frames - offset);
            tmp_l.fill(0.0f);
            tmp_r.fill(0.0f);

            // Step control smoothers once per block, interpolate inside voice loop if needed.
            float bend_st = 0.0f, mod_v = 0.0f;
            for (int i = 0; i < n; ++i) {
                bend_st = bend_.step();
                mod_v = mod_.step();
            }

            const float bend_ratio = std::pow(2.0f, bend_st * (1.0f / 12.0f));
            const float vib_base_cents = (id_ == InstrumentId::Violin ? 11.0f : 5.5f) + vib_scale * mod_v;

            for (auto &v : voices_) {
                if (!v.active) continue;

                const float base_hz = midi_to_hz(static_cast<float>(v.note)) * bend_ratio;
                // Dynamic bow brightness rises with velocity, envelope, and modulation.
                const float bright = clampf(0.22f + 0.58f * v.vel_norm * v.env + 0.25f * mod_v, 0.1f, 1.0f);
                const float fc = std::min(max_fc, base_hz * (2.2f + 7.5f * bright) + 220.0f);
                v.filt.set_cutoff_q(fc, 0.72f, fs_);

                const float vib_onset = clampf(static_cast<float>(v.age) / (0.18f * fs_), 0.0f, 1.0f);
                const float vib_cents = vib_base_cents * (0.25f + 0.75f * vib_onset);
                const float fund_mix = (id_ == InstrumentId::Contrabass) ? 0.42f :
                                       (id_ == InstrumentId::Cello) ? 0.26f : 0.14f;

                float dts[5]{};
                float pan_l[5]{}, pan_r[5]{};
                for (int p = 0; p < players_; ++p) {
                    if (--v.drift_cnt[p] <= 0) {
                        v.drift_target[p] = rng_.next_sym() * 3.5f;
                        v.drift_cnt[p] = 10000 + static_cast<int>(rng_.next_f01() * 24000.0f);
                    }
                    v.drift[p] += 0.015f * (v.drift_target[p] - v.drift[p]);
                    const float p_ang = (pan_spread_[p] * 0.5f + 0.5f) * (kPi * 0.5f);
                    pan_l[p] = std::cos(p_ang);
                    pan_r[p] = std::sin(p_ang);
                    const float total_cents = v.detune_cents[p] + v.drift[p];
                    dts[p] = (base_hz * std::pow(2.0f, total_cents * (1.0f / 1200.0f))) / fs_;
                    v.vib[p].renorm();
                }

                for (int i = 0; i < n; ++i) {
                    if (v.stage == EnvStage::Attack) {
                        v.env += v.atk_inc;
                        if (v.env >= 1.0f) {
                            v.env = 1.0f;
                            v.stage = EnvStage::Sustain;
                        }
                    } else if (v.stage == EnvStage::Release) {
                        v.env *= v.rel_mul;
                        if (v.env < 1.0e-4f) {
                            v.active = false;
                            v.env = 0.0f;
                            break;
                        }
                    }

                    v.bow_accent *= 0.9990f;
                    float sum_l = 0.0f, sum_r = 0.0f;
                    for (int p = 0; p < players_; ++p) {
                        const float vib = v.vib[p].step() * vib_cents;
                        const float dt = dts[p] * (1.0f + vib * 0.00057762265f);
                        float ph = v.phase[p] + dt;
                        if (ph >= 1.0f) ph -= 1.0f;
                        v.phase[p] = ph;

                        float s = blep_saw(ph, dt);
                        s += fund_mix * std::sin(kTwoPi * ph);
                        sum_l += s * pan_l[p];
                        sum_r += s * pan_r[p];
                    }

                    const float noise = bow_bp_.bp(rng_.next_sym()) * (0.025f + 0.075f * v.bow_accent) * (0.4f + 0.6f * v.vel_norm);
                    const float mono_src = 0.5f * (sum_l + sum_r) * v.norm_gain + noise;
                    const float filt_m = v.filt.lp(mono_src);
                    const float diff_sig = (sum_l - sum_r) * 0.5f * v.norm_gain;
                    const float env_g = v.env * v.vel_amp * base_gain_;

                    tmp_l[i] += (filt_m + diff_sig * 0.6f) * env_g;
                    tmp_r[i] += (filt_m - diff_sig * 0.6f) * env_g;
                    ++v.age;
                }
                v.filt.flush();
            }

            bow_bp_.flush();
            for (int i = 0; i < n; ++i) {
                float sl = tmp_l[i];
                float sr = tmp_r[i];
                body_.process(sl, sr);
                left[offset + i] += sl;
                right[offset + i] += sr;
            }
            body_.flush();
            offset += n;
            sample_pos_ += n;
        }
    }

private:
    enum class EnvStage : uint8_t { Attack, Sustain, Release };

    struct Voice {
        bool active = false;
        bool held = false;
        bool tremolo = false;
        uint8_t note = 0;
        float vel_amp = 0.0f;
        float vel_norm = 0.0f;
        float env = 0.0f;
        float atk_inc = 0.001f;
        float rel_mul = 0.999f;
        float bow_accent = 0.0f;
        float norm_gain = 1.0f;
        int age = 0;
        EnvStage stage = EnvStage::Attack;
        std::array<float, 5> phase{};
        std::array<float, 5> detune_cents{};
        std::array<float, 5> drift{};
        std::array<float, 5> drift_target{};
        std::array<int, 5> drift_cnt{};
        std::array<Phasor, 5> vib{};
        Svf filt{};
    };

    Voice *allocate_voice() {
        for (auto &v : voices_) {
            if (!v.active) return &v;
        }
        Voice *quiet = &voices_[0];
        for (auto &v : voices_) {
            if (v.env < quiet->env) quiet = &v;
        }
        return quiet;
    }

    InstrumentId id_;
    float fs_;
    Rng rng_;
    int players_ = 1;
    std::array<float, 5> base_detune_{};
    std::array<float, 5> pan_spread_{};
    float vib_base_hz_ = 5.0f;
    float base_gain_ = 0.25f;
    Smoother bend_{};
    Smoother mod_{};
    StereoBodyEq body_{};
    Svf bow_bp_{};
    std::array<Voice, 16> voices_{};
    std::array<double, 128> last_on_time_{};
    int64_t sample_pos_ = 0;
};

// -----------------------------------------------------------------------------
// 2. Karplus-Strong Plucked & Struck Strings (Harp 46, Pizzicato 45, Piano 0..2)
// -----------------------------------------------------------------------------
class PluckedStringInstrument final : public IInstrument {
public:
    PluckedStringInstrument(InstrumentId id, int sr, uint32_t seed)
        : id_(id), fs_(static_cast<float>(sr)), rng_(seed) {
        bend_.set_time_ms(14.0f, fs_);
        mod_.set_time_ms(18.0f, fs_);

        const int max_delay = static_cast<int>(fs_ / 22.0f) + 16; // Supports down to ~22 Hz with -2 st bend.
        for (auto &v : voices_) {
            v.buf[0].assign(max_delay, 0.0f);
            if (id_ == InstrumentId::Piano || id_ == InstrumentId::Pizzicato) {
                v.buf[1].assign(max_delay, 0.0f);
            }
            v.mask_len = max_delay;
        }

        if (id_ == InstrumentId::Harp) {
            body_.set_peak(0, 185.0f, 1.5f, 3.0f, fs_);
            body_.set_peak(1, 410.0f, 1.6f, 2.2f, fs_);
            body_.set_peak(2, 950.0f, 1.4f, 1.5f, fs_);
            body_.set_lp(3, 7200.0f, 0.7f, fs_);
            base_gain_ = 0.56f;
        } else if (id_ == InstrumentId::Pizzicato) {
            body_.set_low_shelf(0, 120.0f, 0.8f, 2.8f, fs_);
            body_.set_peak(1, 245.0f, 1.8f, 3.5f, fs_);
            body_.set_peak(2, 530.0f, 1.6f, 2.2f, fs_);
            body_.set_lp(3, 3800.0f, 0.7f, fs_);
            base_gain_ = 0.62f;
        } else { // Piano
            body_.set_low_shelf(0, 105.0f, 0.7f, 2.0f, fs_);
            body_.set_peak(1, 280.0f, 1.2f, 2.0f, fs_);
            body_.set_peak(2, 1150.0f, 1.1f, 1.2f, fs_);
            body_.set_lp(3, 8600.0f, 0.7f, fs_);
            base_gain_ = 0.52f;
        }
        dc_l_.set_cutoff(18.0f, fs_);
        dc_r_.set_cutoff(18.0f, fs_);
    }

    void note_on(uint8_t note, uint8_t velocity) override {
        Voice *v = allocate_voice();
        const float vnorm = clampf(static_cast<float>(velocity) * (1.0f / 127.0f), 0.0f, 1.0f);
        const float amp = vel_to_amp(velocity);
        const float f0 = midi_to_hz(static_cast<float>(note));

        v->active = true;
        v->held = true;
        v->note = note;
        v->vel_amp = amp;
        v->age = 0;
        v->damping_active = false;
        v->damp_env = 1.0f;
        v->num_strings = (id_ == InstrumentId::Harp) ? 1 : 2;
        v->fade_in_len = static_cast<int>(0.002f * fs_); // 2 ms anti-click onset.

        // Natural register-dependent string decay (bass sustains longer than treble).
        const float midi_f = static_cast<float>(note);
        if (id_ == InstrumentId::Harp) {
            v->t60 = clampf(5.6f - (midi_f - 36.0f) * 0.095f, 0.85f, 6.2f);
            v->lp_d = clampf(0.09f + (midi_f - 36.0f) * 0.0018f, 0.05f, 0.24f);
            v->detune_cents[0] = 0.0f;
            v->pan = clampf((midi_f - 60.0f) * 0.011f, -0.32f, 0.32f);
        } else if (id_ == InstrumentId::Pizzicato) {
            v->t60 = clampf(1.25f - (midi_f - 36.0f) * 0.020f, 0.22f, 1.4f);
            v->lp_d = clampf(0.26f + (1.0f - vnorm) * 0.14f, 0.22f, 0.45f);
            v->detune_cents[0] = -4.5f;
            v->detune_cents[1] =  4.5f;
            v->pan = clampf((midi_f - 55.0f) * 0.006f, -0.18f, 0.18f);
        } else { // Piano
            v->t60 = clampf(7.2f - (midi_f - 28.0f) * 0.088f, 1.0f, 8.2f);
            v->lp_d = clampf(0.14f + (1.0f - vnorm) * 0.18f + (midi_f - 48.0f) * 0.0012f, 0.08f, 0.40f);
            // Unison bichord detuning produces realistic piano bloom without sounding out of tune.
            const float spread = (note < 40) ? 0.5f : 1.3f;
            v->detune_cents[0] = -spread;
            v->detune_cents[1] =  spread;
            v->pan = clampf((midi_f - 60.0f) * 0.012f, -0.35f, 0.35f);
        }

        // Fill delay lines with shaped velocity-dependent pluck/hammer excitation.
        const int p_init = std::max(8, std::min(v->mask_len - 8, static_cast<int>(std::lround(fs_ / f0))));
        const float pluck_pos = (id_ == InstrumentId::Harp) ? 0.24f :
                                (id_ == InstrumentId::Pizzicato) ? 0.20f : 0.14f;
        const int comb_m = std::max(1, static_cast<int>(pluck_pos * static_cast<float>(p_init)));
        const float excit_fc = (id_ == InstrumentId::Harp) ? (900.0f + 4200.0f * vnorm) :
                               (id_ == InstrumentId::Pizzicato) ? (600.0f + 2200.0f * vnorm) :
                               (700.0f + 5400.0f * vnorm * vnorm);

        for (int s = 0; s < v->num_strings; ++s) {
            std::fill(v->buf[s].begin(), v->buf[s].end(), 0.0f);
            v->lp_z[s] = 0.0f;
            v->ap_x[s] = 0.0f;
            v->ap_y[s] = 0.0f;
            v->write_idx[s] = 0;

            OnePoleLp ex_lp;
            ex_lp.set_cutoff(excit_fc, fs_);
            // Store one smoothed period ending immediately behind write_idx = 0.
            // Using temporary comb cancellation shapes missing harmonics like a real pluck position.
            float mean = 0.0f;
            for (int i = 0; i < p_init; ++i) {
                const float r = rng_.next_sym();
                const float s_lp = ex_lp.process(r);
                const float w_hann = 0.5f - 0.5f * std::cos(kTwoPi * static_cast<float>(i) / static_cast<float>(p_init));
                const float val = s_lp * (0.45f + 0.55f * w_hann);
                v->buf[s][i] = val;
                mean += val;
            }
            mean /= static_cast<float>(p_init);
            // Remove DC and apply pluck-position comb notch.
            for (int i = 0; i < p_init; ++i) {
                v->buf[s][i] -= mean;
            }
            for (int i = p_init - 1; i >= comb_m; --i) {
                v->buf[s][i] = (v->buf[s][i] - 0.72f * v->buf[s][i - comb_m]) * 0.75f;
            }
            v->write_idx[s] = p_init;
        }

        // Piano hammer felt knock (brief low-mid thump on strike).
        v->knock_env = (id_ == InstrumentId::Piano) ? (0.14f + 0.20f * vnorm) :
                       (id_ == InstrumentId::Pizzicato) ? 0.10f : 0.0f;
        v->knock_ph.set_freq(110.0f + clampf(midi_f * 1.4f, 0.0f, 180.0f), fs_);
        v->knock_ph.reset(0.0f);
    }

    void note_off(uint8_t note) override {
        // Harp and pizzicato ring out fully by themselves on short GM notes.
        if (id_ == InstrumentId::Harp || id_ == InstrumentId::Pizzicato) {
            return;
        }
        // Piano: short staccato notes (< 0.18 s) release gently so they stay lush rather than choked.
        for (auto &v : voices_) {
            if (v.active && v.note == note && v.held) {
                v.held = false;
                v.damping_active = true;
                const float age_s = static_cast<float>(v.age) / fs_;
                const float dam_s = (age_s < 0.18f)
                    ? clampf(1.35f - (static_cast<float>(v.note) - 48.0f) * 0.014f, 0.70f, 1.80f)
                    : clampf(0.45f - (static_cast<float>(v.note) - 48.0f) * 0.005f, 0.22f, 0.65f);
                v.damp_mul = std::exp(-1.0f / std::max(100.0f, dam_s * fs_));
            }
        }
    }

    void set_pitch_bend(float semitones) override { bend_.target = semitones; }
    void set_modulation(float amount01) override { mod_.target = clampf(amount01, 0.0f, 1.0f); }

    bool is_active() const override {
        for (const auto &v : voices_) {
            if (v.active) return true;
        }
        return false;
    }

    void reset() override {
        for (auto &v : voices_) {
            v.active = false;
            v.held = false;
            v.damp_env = 0.0f;
        }
        body_.reset();
        dc_l_.reset();
        dc_r_.reset();
    }

    void render(float *left, float *right, int frames) override {
        if (!is_active()) return;

        std::array<float, kBlock> tmp_l{};
        std::array<float, kBlock> tmp_r{};

        int offset = 0;
        while (offset < frames) {
            const int n = std::min(kBlock, frames - offset);
            tmp_l.fill(0.0f);
            tmp_r.fill(0.0f);

            float bend_st = 0.0f;
            for (int i = 0; i < n; ++i) {
                bend_st = bend_.step();
                (void)mod_.step();
            }
            const float bend_ratio = std::pow(2.0f, bend_st * (1.0f / 12.0f));

            for (auto &v : voices_) {
                if (!v.active) continue;

                const float f_note = midi_to_hz(static_cast<float>(v.note)) * bend_ratio;
                const float g_loop = clampf(std::pow(10.0f, -3.0f / (v.t60 * f_note)), 0.70f, 0.9992f);
                const float d = v.lp_d;
                const float ap_c = (id_ == InstrumentId::Piano && v.note < 78) ? 0.08f : 0.0f;
                const float p_ang = (v.pan * 0.5f + 0.5f) * (kPi * 0.5f);
                const float pl = std::cos(p_ang);
                const float pr = std::sin(p_ang);
                const float s_norm = (v.num_strings == 2) ? 0.7071f : 1.0f;

                float delay_s[2]{};
                for (int s = 0; s < v.num_strings; ++s) {
                    const float f0 = f_note * std::pow(2.0f, v.detune_cents[s] * (1.0f / 1200.0f));
                    const float w0 = kTwoPi * f0 / fs_;
                    // Exact phase-delay compensation for the one-pole loop LP and optional dispersion allpass.
                    const float tau_lp = std::atan2(d * std::sin(w0), (1.0f - d) + d * std::cos(w0)) / w0;
                    float tau_ap = 0.0f;
                    if (ap_c > 0.0f) {
                        const float num = (ap_c * ap_c - 1.0f) * std::sin(w0);
                        const float den = 2.0f * ap_c + (1.0f + ap_c * ap_c) * std::cos(w0);
                        tau_ap = -std::atan2(num, den) / w0;
                    }
                    const float period = fs_ / std::max(22.0f, f0);
                    delay_s[s] = clampf(period - tau_lp - tau_ap, 4.0f, static_cast<float>(v.mask_len - 5));
                }

                float max_abs = 0.0f;
                for (int i = 0; i < n; ++i) {
                    if (v.damping_active) {
                        v.damp_env *= v.damp_mul;
                        if (v.damp_env < 1.0e-4f) {
                            v.active = false;
                            break;
                        }
                    }

                    const float atk_fade = (v.age < v.fade_in_len)
                        ? (static_cast<float>(v.age) / static_cast<float>(v.fade_in_len))
                        : 1.0f;

                    float out_s = 0.0f;
                    for (int s = 0; s < v.num_strings; ++s) {
                        auto &buf = v.buf[s];
                        const int len = v.mask_len;
                        const int w = v.write_idx[s];

                        // Centered 4-point cubic Lagrange interpolation at fractional delay D = N + 1 + mu.
                        const int n_int = static_cast<int>(std::floor(delay_s[s] - 1.0f));
                        const float mu = (delay_s[s] - 1.0f) - static_cast<float>(n_int);
                        int i0 = w - n_int;
                        if (i0 < 0) i0 += len;
                        int i1 = i0 - 1; if (i1 < 0) i1 += len;
                        int i2 = i1 - 1; if (i2 < 0) i2 += len;
                        int i3 = i2 - 1; if (i3 < 0) i3 += len;

                        const float c0 = -mu * (mu - 1.0f) * (mu - 2.0f) * (1.0f / 6.0f);
                        const float c1 = (mu + 1.0f) * (mu - 1.0f) * (mu - 2.0f) * 0.5f;
                        const float c2 = -(mu + 1.0f) * mu * (mu - 2.0f) * 0.5f;
                        const float c3 = (mu + 1.0f) * mu * (mu - 1.0f) * (1.0f / 6.0f);
                        float x = c0 * buf[i0] + c1 * buf[i1] + c2 * buf[i2] + c3 * buf[i3];

                        // One-pole damping low-pass.
                        float lp = (1.0f - d) * x + d * v.lp_z[s];
                        v.lp_z[s] = lp;

                        // Subtle piano string stiffness dispersion.
                        if (ap_c > 0.0f) {
                            const float ap = ap_c * lp + v.ap_x[s] - ap_c * v.ap_y[s];
                            v.ap_x[s] = lp;
                            v.ap_y[s] = ap;
                            lp = ap;
                        }

                        const float fb = flush_denormal(lp * g_loop);
                        buf[w] = fb;
                        v.write_idx[s] = (w + 1 >= len) ? 0 : (w + 1);
                        out_s += x;
                    }

                    // Brief felt/wood strike knock.
                    float knock = 0.0f;
                    if (v.knock_env > 1.0e-4f) {
                        knock = v.knock_ph.step() * v.knock_env;
                        v.knock_env *= 0.985f;
                    }

                    const float sample = (out_s * s_norm + knock) * v.vel_amp * v.damp_env * atk_fade * base_gain_;
                    max_abs = std::max(max_abs, std::fabs(sample));
                    tmp_l[i] += sample * pl;
                    tmp_r[i] += sample * pr;
                    ++v.age;
                }

                // Release voice once naturally decayed below -82 dB.
                if (v.age > static_cast<int>(0.08f * fs_) && max_abs < 8.0e-5f) {
                    v.active = false;
                }
                v.knock_ph.renorm();
                for (int s = 0; s < v.num_strings; ++s) {
                    v.lp_z[s] = flush_denormal(v.lp_z[s]);
                    v.ap_x[s] = flush_denormal(v.ap_x[s]);
                    v.ap_y[s] = flush_denormal(v.ap_y[s]);
                }
            }

            for (int i = 0; i < n; ++i) {
                float sl = dc_l_.process(tmp_l[i]);
                float sr = dc_r_.process(tmp_r[i]);
                body_.process(sl, sr);
                left[offset + i] += sl;
                right[offset + i] += sr;
            }
            dc_l_.flush();
            dc_r_.flush();
            body_.flush();
            offset += n;
        }
    }

private:
    struct Voice {
        bool active = false;
        bool held = false;
        bool damping_active = false;
        uint8_t note = 0;
        int num_strings = 1;
        int mask_len = 2048;
        int age = 0;
        int fade_in_len = 88;
        float vel_amp = 0.0f;
        float t60 = 2.0f;
        float lp_d = 0.2f;
        float damp_env = 1.0f;
        float damp_mul = 0.999f;
        float pan = 0.0f;
        float knock_env = 0.0f;
        Phasor knock_ph{};
        std::array<float, 2> detune_cents{};
        std::array<float, 2> lp_z{};
        std::array<float, 2> ap_x{};
        std::array<float, 2> ap_y{};
        std::array<int, 2> write_idx{};
        std::array<std::vector<float>, 2> buf{};
    };

    Voice *allocate_voice() {
        for (auto &v : voices_) {
            if (!v.active) return &v;
        }
        // Steal oldest voice cleanly.
        Voice *old = &voices_[0];
        for (auto &v : voices_) {
            if (v.age > old->age) old = &v;
        }
        return old;
    }

    InstrumentId id_;
    float fs_;
    Rng rng_;
    float base_gain_ = 0.55f;
    Smoother bend_{};
    Smoother mod_{};
    StereoBodyEq body_{};
    OnePoleHp dc_l_{}, dc_r_{};
    std::array<Voice, 16> voices_{};
};

// -----------------------------------------------------------------------------
// 3. Brass Section (Horn 60, Trombone 57, Trumpet 56)
// -----------------------------------------------------------------------------
class BrassSection final : public IInstrument {
public:
    BrassSection(InstrumentId id, int sr, uint32_t seed)
        : id_(id), fs_(static_cast<float>(sr)), rng_(seed) {
        bend_.set_time_ms(14.0f, fs_);
        mod_.set_time_ms(18.0f, fs_);

        if (id_ == InstrumentId::Horn) {
            players_ = 2;
            detune_ = {-4.8f, 4.8f};
            body_.set_low_shelf(0, 140.0f, 0.7f, 2.5f, fs_);
            body_.set_peak(1, 360.0f, 1.3f, 2.8f, fs_);
            body_.set_peak(2, 950.0f, 1.5f, 1.2f, fs_);
            body_.set_lp(3, 3200.0f, 0.7f, fs_);
            base_gain_ = 0.30f;
        } else if (id_ == InstrumentId::Trombone) {
            players_ = 2;
            detune_ = {-4.0f, 4.0f};
            body_.set_low_shelf(0, 110.0f, 0.7f, 3.8f, fs_);
            body_.set_peak(1, 480.0f, 1.3f, 2.2f, fs_);
            body_.set_peak(2, 1150.0f, 1.4f, 1.8f, fs_);
            body_.set_lp(3, 4600.0f, 0.7f, fs_);
            base_gain_ = 0.28f;
        } else { // Trumpet
            players_ = 1;
            detune_ = {0.0f};
            body_.set_peak(0, 1250.0f, 1.8f, 3.0f, fs_);
            body_.set_peak(1, 2400.0f, 1.6f, 2.5f, fs_);
            body_.set_peak(2, 420.0f, 1.1f, -1.5f, fs_);
            body_.set_lp(3, 6800.0f, 0.7f, fs_);
            base_gain_ = 0.28f;
        }
        breath_bp_.set_cutoff_q(1100.0f, 1.1f, fs_);
    }

    void note_on(uint8_t note, uint8_t velocity) override {
        Voice *v = allocate_voice();
        const float vnorm = static_cast<float>(velocity) * (1.0f / 127.0f);
        v->active = true;
        v->held = true;
        v->note = note;
        v->vel_amp = vel_to_amp(velocity);
        v->vel_norm = vnorm;
        v->env = 0.0f;
        v->stage = EnvStage::Attack;
        v->age = 0;
        v->chiff = 0.65f + 0.35f * vnorm;

        const float atk_ms = (id_ == InstrumentId::Horn) ? (45.0f + (1.0f - vnorm) * 50.0f) :
                             (id_ == InstrumentId::Trombone) ? (30.0f + (1.0f - vnorm) * 35.0f) :
                             (16.0f + (1.0f - vnorm) * 18.0f);
        const float rel_ms = (id_ == InstrumentId::Horn) ? 280.0f :
                             (id_ == InstrumentId::Trombone) ? 210.0f : 150.0f;
        v->atk_inc = 1.0f / std::max(8.0f, atk_ms * 0.001f * fs_);
        v->rel_mul = std::exp(-1.0f / std::max(16.0f, rel_ms * 0.001f * fs_));
        v->filt.reset();

        for (int p = 0; p < players_; ++p) {
            v->phase[p] = rng_.next_f01();
            v->vib[p].set_freq(4.8f + rng_.next_sym() * 0.3f, fs_);
            v->vib[p].reset(rng_.next_f01() * kTwoPi);
        }
    }

    void note_off(uint8_t note) override {
        for (auto &v : voices_) {
            if (v.active && v.note == note && v.held) {
                v.held = false;
                v.stage = EnvStage::Release;
            }
        }
    }

    void set_pitch_bend(float semitones) override { bend_.target = semitones; }
    void set_modulation(float amount01) override { mod_.target = clampf(amount01, 0.0f, 1.0f); }

    bool is_active() const override {
        for (const auto &v : voices_) if (v.active) return true;
        return false;
    }

    void reset() override {
        for (auto &v : voices_) v = Voice{};
        body_.reset();
        breath_bp_.reset();
    }

    void render(float *left, float *right, int frames) override {
        if (!is_active()) return;

        std::array<float, kBlock> tmp{};
        int offset = 0;
        while (offset < frames) {
            const int n = std::min(kBlock, frames - offset);
            tmp.fill(0.0f);

            float bend_st = 0.0f, mod_v = 0.0f;
            for (int i = 0; i < n; ++i) {
                bend_st = bend_.step();
                mod_v = mod_.step();
            }
            const float bend_ratio = std::pow(2.0f, bend_st * (1.0f / 12.0f));
            const float norm_p = 1.0f / std::sqrt(static_cast<float>(players_));

            for (auto &v : voices_) {
                if (!v.active) continue;
                const float base_hz = midi_to_hz(static_cast<float>(v.note)) * bend_ratio;
                float dts[2]{};
                for (int p = 0; p < players_; ++p) {
                    dts[p] = (base_hz * std::pow(2.0f, detune_[p] * (1.0f / 1200.0f))) / fs_;
                    v.vib[p].renorm();
                }

                // Brightness and subtle brass rasp open directly with dynamics and envelope.
                const float dyn = v.vel_norm * v.env;
                const float fc_lo = (id_ == InstrumentId::Horn) ? 260.0f :
                                    (id_ == InstrumentId::Trombone) ? 300.0f : 520.0f;
                const float fc_hi = (id_ == InstrumentId::Horn) ? 2100.0f :
                                    (id_ == InstrumentId::Trombone) ? 3500.0f : 5600.0f;
                v.filt.set_cutoff_q(fc_lo + (fc_hi - fc_lo) * (dyn * dyn * 0.7f + dyn * 0.3f), 0.95f, fs_);
                const float drive = 1.0f + ((id_ == InstrumentId::Horn) ? 1.1f : 1.8f) * dyn;
                const float fund_w = (id_ == InstrumentId::Horn) ? 0.38f :
                                     (id_ == InstrumentId::Trombone) ? 0.22f : 0.12f;
                const float vib_cents = ((id_ == InstrumentId::Trumpet) ? 5.0f : 2.5f) + 16.0f * mod_v;

                for (int i = 0; i < n; ++i) {
                    if (v.stage == EnvStage::Attack) {
                        v.env += v.atk_inc;
                        if (v.env >= 1.0f) { v.env = 1.0f; v.stage = EnvStage::Sustain; }
                    } else if (v.stage == EnvStage::Release) {
                        v.env *= v.rel_mul;
                        if (v.env < 1.0e-4f) { v.active = false; break; }
                    }

                    v.chiff *= 0.9965f;
                    float s = 0.0f;
                    for (int p = 0; p < players_; ++p) {
                        const float vib = v.vib[p].step() * vib_cents;
                        const float dt = dts[p] * (1.0f + vib * 0.00057762265f);
                        float ph = v.phase[p] + dt;
                        if (ph >= 1.0f) ph -= 1.0f;
                        v.phase[p] = ph;
                        s += blep_saw(ph, dt) + fund_w * std::sin(kTwoPi * ph);
                    }
                    s *= norm_p;
                    const float breath = breath_bp_.bp(rng_.next_sym()) * (0.022f + 0.085f * v.chiff);
                    // Asymmetric soft clip imparts realistic brassy rasp at loud swells.
                    const float brass = std::tanh(drive * (s + 0.08f * s * s)) / std::tanh(drive);
                    const float out_s = v.filt.lp(brass + breath) * v.env * v.vel_amp * base_gain_;
                    tmp[i] += out_s;
                    ++v.age;
                }
                v.filt.flush();
            }

            breath_bp_.flush();
            for (int i = 0; i < n; ++i) {
                float sl = tmp[i], sr = tmp[i];
                body_.process(sl, sr);
                left[offset + i] += sl;
                right[offset + i] += sr;
            }
            body_.flush();
            offset += n;
        }
    }

private:
    enum class EnvStage : uint8_t { Attack, Sustain, Release };

    struct Voice {
        bool active = false;
        bool held = false;
        uint8_t note = 0;
        float vel_amp = 0.0f;
        float vel_norm = 0.0f;
        float env = 0.0f;
        float atk_inc = 0.001f;
        float rel_mul = 0.999f;
        float chiff = 0.0f;
        int age = 0;
        EnvStage stage = EnvStage::Attack;
        std::array<float, 2> phase{};
        std::array<Phasor, 2> vib{};
        Svf filt{};
    };

    Voice *allocate_voice() {
        for (auto &v : voices_) if (!v.active) return &v;
        Voice *old = &voices_[0];
        for (auto &v : voices_) if (v.age > old->age) old = &v;
        return old;
    }

    InstrumentId id_;
    float fs_;
    Rng rng_;
    int players_ = 2;
    std::array<float, 2> detune_{};
    float base_gain_ = 0.28f;
    Smoother bend_{}, mod_{};
    StereoBodyEq body_{};
    Svf breath_bp_{};
    std::array<Voice, 10> voices_{};
};

// -----------------------------------------------------------------------------
// 4. Woodwinds (Clarinet 71, Oboe 68)
// -----------------------------------------------------------------------------
class WoodwindInstrument final : public IInstrument {
public:
    WoodwindInstrument(InstrumentId id, int sr, uint32_t seed)
        : id_(id), fs_(static_cast<float>(sr)), rng_(seed) {
        bend_.set_time_ms(14.0f, fs_);
        mod_.set_time_ms(18.0f, fs_);

        if (id_ == InstrumentId::Clarinet) {
            body_.set_peak(0, 420.0f, 1.3f, 2.2f, fs_);
            body_.set_peak(1, 1300.0f, 1.5f, 1.0f, fs_);
            body_.set_lp(2, 3400.0f, 0.7f, fs_);
            body_.set_peak(3, 2200.0f, 1.0f, -1.5f, fs_);
            base_gain_ = 0.30f;
        } else { // Oboe double-reed formants
            f1_.set_cutoff_q(1120.0f, 3.6f, fs_);
            f2_.set_cutoff_q(2680.0f, 4.0f, fs_);
            body_.set_peak(0, 1100.0f, 1.8f, 3.8f, fs_);
            body_.set_peak(1, 2650.0f, 1.8f, 2.8f, fs_);
            body_.set_peak(2, 380.0f, 1.2f, -3.0f, fs_);
            body_.set_lp(3, 5200.0f, 0.7f, fs_);
            base_gain_ = 0.30f;
        }
        breath_bp_.set_cutoff_q(1800.0f, 1.2f, fs_);
    }

    void note_on(uint8_t note, uint8_t velocity) override {
        Voice *v = allocate_voice();
        const float vnorm = static_cast<float>(velocity) * (1.0f / 127.0f);
        v->active = true;
        v->held = true;
        v->note = note;
        v->vel_amp = vel_to_amp(velocity);
        v->vel_norm = vnorm;
        v->env = 0.0f;
        v->stage = EnvStage::Attack;
        v->age = 0;
        v->phase = rng_.next_f01();
        v->chiff = 0.55f + 0.45f * vnorm;
        const float atk_ms = (id_ == InstrumentId::Clarinet) ? 32.0f : 26.0f;
        v->atk_inc = 1.0f / std::max(8.0f, atk_ms * 0.001f * fs_);
        v->rel_mul = std::exp(-1.0f / (0.125f * fs_));
        v->vib.set_freq((id_ == InstrumentId::Oboe) ? 5.2f : 4.7f, fs_);
        v->vib.reset(rng_.next_f01() * kTwoPi);
        v->filt.reset();
    }

    void note_off(uint8_t note) override {
        for (auto &v : voices_) {
            if (v.active && v.note == note && v.held) {
                v.held = false;
                v.stage = EnvStage::Release;
            }
        }
    }

    void set_pitch_bend(float semitones) override { bend_.target = semitones; }
    void set_modulation(float amount01) override { mod_.target = clampf(amount01, 0.0f, 1.0f); }

    bool is_active() const override {
        for (const auto &v : voices_) if (v.active) return true;
        return false;
    }

    void reset() override {
        for (auto &v : voices_) v = Voice{};
        body_.reset();
        f1_.reset(); f2_.reset();
        breath_bp_.reset();
    }

    void render(float *left, float *right, int frames) override {
        if (!is_active()) return;

        std::array<float, kBlock> tmp{};
        int offset = 0;
        while (offset < frames) {
            const int n = std::min(kBlock, frames - offset);
            tmp.fill(0.0f);

            float bend_st = 0.0f, mod_v = 0.0f;
            for (int i = 0; i < n; ++i) {
                bend_st = bend_.step();
                mod_v = mod_.step();
            }
            const float bend_ratio = std::pow(2.0f, bend_st * (1.0f / 12.0f));
            const float vib_cents = ((id_ == InstrumentId::Oboe) ? 7.0f : 3.5f) + 18.0f * mod_v;

            for (auto &v : voices_) {
                if (!v.active) continue;
                const float base_hz = midi_to_hz(static_cast<float>(v.note)) * bend_ratio;
                const float dt_base = base_hz / fs_;
                const float fc = (id_ == InstrumentId::Clarinet)
                    ? (750.0f + 2200.0f * v.vel_norm * v.env)
                    : (1400.0f + 3200.0f * v.vel_norm * v.env);
                v.filt.set_cutoff_q(fc, 0.8f, fs_);
                v.vib.renorm();

                for (int i = 0; i < n; ++i) {
                    if (v.stage == EnvStage::Attack) {
                        v.env += v.atk_inc;
                        if (v.env >= 1.0f) { v.env = 1.0f; v.stage = EnvStage::Sustain; }
                    } else if (v.stage == EnvStage::Release) {
                        v.env *= v.rel_mul;
                        if (v.env < 1.0e-4f) { v.active = false; break; }
                    }
                    v.chiff *= 0.996f;
                    const float vib = v.vib.step() * vib_cents;
                    const float dt = dt_base * (1.0f + vib * 0.00057762265f);
                    float ph = v.phase + dt;
                    if (ph >= 1.0f) ph -= 1.0f;
                    v.phase = ph;

                    // Clarinet: odd-biased hollow square; Oboe: narrow pulse + saw double-reed core.
                    float s = (id_ == InstrumentId::Clarinet)
                        ? blep_pulse(ph, dt, 0.48f) * 0.72f
                        : (0.65f * blep_saw(ph, dt) + 0.35f * blep_pulse(ph, dt, 0.25f));
                    const float breath = breath_bp_.bp(rng_.next_sym()) * (0.020f + 0.060f * v.chiff);
                    tmp[i] += v.filt.lp(s + breath) * v.env * v.vel_amp * base_gain_;
                    ++v.age;
                }
                v.filt.flush();
            }

            breath_bp_.flush();
            for (int i = 0; i < n; ++i) {
                float x = tmp[i];
                if (id_ == InstrumentId::Oboe) {
                    x = 0.55f * x + 0.50f * f1_.bp(x) + 0.38f * f2_.bp(x);
                }
                float sl = x, sr = x;
                body_.process(sl, sr);
                left[offset + i] += sl;
                right[offset + i] += sr;
            }
            f1_.flush(); f2_.flush();
            body_.flush();
            offset += n;
        }
    }

private:
    enum class EnvStage : uint8_t { Attack, Sustain, Release };

    struct Voice {
        bool active = false;
        bool held = false;
        uint8_t note = 0;
        float vel_amp = 0.0f;
        float vel_norm = 0.0f;
        float env = 0.0f;
        float atk_inc = 0.001f;
        float rel_mul = 0.999f;
        float phase = 0.0f;
        float chiff = 0.0f;
        int age = 0;
        EnvStage stage = EnvStage::Attack;
        Phasor vib{};
        Svf filt{};
    };

    Voice *allocate_voice() {
        for (auto &v : voices_) if (!v.active) return &v;
        Voice *old = &voices_[0];
        for (auto &v : voices_) if (v.age > old->age) old = &v;
        return old;
    }

    InstrumentId id_;
    float fs_;
    Rng rng_;
    float base_gain_ = 0.30f;
    Smoother bend_{}, mod_{};
    StereoBodyEq body_{};
    Svf f1_{}, f2_{}, breath_bp_{};
    std::array<Voice, 6> voices_{};
};

// -----------------------------------------------------------------------------
// 5. Synth Choir Voice (54): steady, in-tune vowel formants, light vibrato
// -----------------------------------------------------------------------------
class SynthVoiceInstrument final : public IInstrument {
public:
    SynthVoiceInstrument(int sr, uint32_t seed)
        : fs_(static_cast<float>(sr)), rng_(seed) {
        bend_.set_time_ms(16.0f, fs_);
        mod_.set_time_ms(20.0f, fs_);
        // Fixed cathedral "ooh/aah" hybrid formants (no wandering).
        f1_.set_cutoff_q(460.0f, 4.2f, fs_);
        f2_.set_cutoff_q(980.0f, 4.8f, fs_);
        f3_.set_cutoff_q(2480.0f, 5.5f, fs_);
        air_bp_.set_cutoff_q(2800.0f, 1.3f, fs_);
        out_lp_.set_cutoff(6200.0f, fs_);
    }

    void note_on(uint8_t note, uint8_t velocity) override {
        Voice *v = allocate_voice();
        v->active = true;
        v->held = true;
        v->note = note;
        v->vel_amp = vel_to_amp(velocity);
        v->env = 0.0f;
        v->stage = EnvStage::Attack;
        v->age = 0;
        v->atk_inc = 1.0f / (0.135f * fs_);
        v->rel_mul = std::exp(-1.0f / (0.50f * fs_));
        for (int p = 0; p < 3; ++p) {
            v->phase[p] = rng_.next_f01();
            v->vib[p].set_freq(4.9f + (p - 1) * 0.18f, fs_);
            v->vib[p].reset(rng_.next_f01() * kTwoPi);
        }
    }

    void note_off(uint8_t note) override {
        for (auto &v : voices_) {
            if (v.active && v.note == note && v.held) {
                v.held = false;
                v.stage = EnvStage::Release;
            }
        }
    }

    void set_pitch_bend(float semitones) override { bend_.target = semitones; }
    void set_modulation(float amount01) override { mod_.target = clampf(amount01, 0.0f, 1.0f); }

    bool is_active() const override {
        for (const auto &v : voices_) if (v.active) return true;
        return false;
    }

    void reset() override {
        for (auto &v : voices_) v = Voice{};
        f1_.reset(); f2_.reset(); f3_.reset();
        air_bp_.reset(); out_lp_.reset();
    }

    void render(float *left, float *right, int frames) override {
        if (!is_active()) return;

        static constexpr float kDetune[3] = {-3.8f, 0.0f, 3.8f};
        std::array<float, kBlock> glot{}, pure{}, breath_buf{};

        int offset = 0;
        while (offset < frames) {
            const int n = std::min(kBlock, frames - offset);
            glot.fill(0.0f);
            pure.fill(0.0f);
            breath_buf.fill(0.0f);

            float bend_st = 0.0f, mod_v = 0.0f;
            for (int i = 0; i < n; ++i) {
                bend_st = bend_.step();
                mod_v = mod_.step();
            }
            const float bend_ratio = std::pow(2.0f, bend_st * (1.0f / 12.0f));
            const float vib_cents = 5.5f + 16.0f * mod_v;

            for (auto &v : voices_) {
                if (!v.active) continue;
                const float base_hz = midi_to_hz(static_cast<float>(v.note)) * bend_ratio;
                // High notes (e.g. MIDI 79..97) lose energy through low vowel formants,
                // so blend in a clear steady fundamental above MIDI 68.
                const float hi_blend = clampf((static_cast<float>(v.note) - 66.0f) / 20.0f, 0.0f, 0.78f);

                float dts[3]{};
                for (int p = 0; p < 3; ++p) {
                    dts[p] = (base_hz * std::pow(2.0f, kDetune[p] * (1.0f / 1200.0f))) / fs_;
                    v.vib[p].renorm();
                }

                for (int i = 0; i < n; ++i) {
                    if (v.stage == EnvStage::Attack) {
                        v.env += v.atk_inc;
                        if (v.env >= 1.0f) { v.env = 1.0f; v.stage = EnvStage::Sustain; }
                    } else if (v.stage == EnvStage::Release) {
                        v.env *= v.rel_mul;
                        if (v.env < 1.0e-4f) { v.active = false; break; }
                    }

                    float g = 0.0f, s = 0.0f;
                    for (int p = 0; p < 3; ++p) {
                        const float vib = v.vib[p].step() * vib_cents;
                        const float dt = dts[p] * (1.0f + vib * 0.00057762265f);
                        float ph = v.phase[p] + dt;
                        if (ph >= 1.0f) ph -= 1.0f;
                        v.phase[p] = ph;
                        g += blep_saw(ph, dt);
                        s += std::sin(kTwoPi * ph);
                    }
                    const float gain = v.env * v.vel_amp * 0.14f;
                    glot[i] += g * gain * (1.0f - 0.55f * hi_blend);
                    pure[i] += s * gain * (0.28f + 0.65f * hi_blend);
                    breath_buf[i] += rng_.next_sym() * gain * 0.18f;
                    ++v.age;
                }
            }

            for (int i = 0; i < n; ++i) {
                const float g = glot[i];
                const float formants = 0.72f * f1_.bp(g) + 0.48f * f2_.bp(g) + 0.20f * f3_.bp(g);
                const float air = air_bp_.bp(breath_buf[i]);
                const float sig = out_lp_.process(formants + pure[i] + air);
                // Slight natural stereo spread between formant body and airy shimmer.
                left[offset + i] += sig + 0.12f * air;
                right[offset + i] += sig - 0.12f * air;
            }
            f1_.flush(); f2_.flush(); f3_.flush();
            air_bp_.flush(); out_lp_.flush();
            offset += n;
        }
    }

private:
    enum class EnvStage : uint8_t { Attack, Sustain, Release };

    struct Voice {
        bool active = false;
        bool held = false;
        uint8_t note = 0;
        float vel_amp = 0.0f;
        float env = 0.0f;
        float atk_inc = 0.001f;
        float rel_mul = 0.999f;
        int age = 0;
        EnvStage stage = EnvStage::Attack;
        std::array<float, 3> phase{};
        std::array<Phasor, 3> vib{};
    };

    Voice *allocate_voice() {
        for (auto &v : voices_) if (!v.active) return &v;
        Voice *old = &voices_[0];
        for (auto &v : voices_) if (v.age > old->age) old = &v;
        return old;
    }

    float fs_;
    Rng rng_;
    Smoother bend_{}, mod_{};
    Svf f1_{}, f2_{}, f3_{}, air_bp_{};
    OnePoleLp out_lp_{};
    std::array<Voice, 10> voices_{};
};

// -----------------------------------------------------------------------------
// 6. Bowed Glass Pad (92): crystalline band-limited additive harmonics + edge air
// -----------------------------------------------------------------------------
class BowedGlassInstrument final : public IInstrument {
public:
    BowedGlassInstrument(int sr, uint32_t seed)
        : fs_(static_cast<float>(sr)), rng_(seed) {
        bend_.set_time_ms(16.0f, fs_);
        mod_.set_time_ms(20.0f, fs_);
        air_bp_.set_cutoff_q(3600.0f, 1.5f, fs_);
    }

    void note_on(uint8_t note, uint8_t velocity) override {
        Voice *v = allocate_voice();
        v->active = true;
        v->held = true;
        v->note = note;
        v->vel_amp = vel_to_amp(velocity);
        v->env = 0.0f;
        v->stage = EnvStage::Attack;
        v->age = 0;
        v->atk_inc = 1.0f / (0.30f * fs_);
        v->rel_mul = std::exp(-1.0f / (0.85f * fs_));
        const float f0 = midi_to_hz(static_cast<float>(note));
        static constexpr float kRatios[5] = {1.0f, 2.0f, 3.0015f, 4.0f, 2.32f};
        for (int h = 0; h < 5; ++h) {
            v->osc[h].set_freq(f0 * kRatios[h], fs_);
            v->osc[h].reset(rng_.next_f01() * kTwoPi);
        }
        v->osc_b.set_freq(f0 * 1.0014f, fs_); // Very subtle beating shimmer.
        v->osc_b.reset(rng_.next_f01() * kTwoPi);
    }

    void note_off(uint8_t note) override {
        for (auto &v : voices_) {
            if (v.active && v.note == note && v.held) {
                v.held = false;
                v.stage = EnvStage::Release;
            }
        }
    }

    void set_pitch_bend(float semitones) override { bend_.target = semitones; }
    void set_modulation(float amount01) override { mod_.target = clampf(amount01, 0.0f, 1.0f); }

    bool is_active() const override {
        for (const auto &v : voices_) if (v.active) return true;
        return false;
    }

    void reset() override {
        for (auto &v : voices_) v = Voice{};
        air_bp_.reset();
    }

    void render(float *left, float *right, int frames) override {
        if (!is_active()) return;
        static constexpr float kRatios[5] = {1.0f, 2.0f, 3.0015f, 4.0f, 2.32f};
        static constexpr float kAmps[5] = {0.62f, 0.22f, 0.14f, 0.07f, 0.045f};

        int offset = 0;
        while (offset < frames) {
            const int n = std::min(kBlock, frames - offset);
            float bend_st = 0.0f, mod_v = 0.0f;
            for (int i = 0; i < n; ++i) {
                bend_st = bend_.step();
                mod_v = mod_.step();
            }
            const float bend_ratio = std::pow(2.0f, bend_st * (1.0f / 12.0f));
            const float limit_hz = 0.43f * fs_;

            for (auto &v : voices_) {
                if (!v.active) continue;
                const float f0 = midi_to_hz(static_cast<float>(v.note)) * bend_ratio;
                bool en[5]{};
                for (int h = 0; h < 5; ++h) {
                    const float fh = f0 * kRatios[h];
                    en[h] = (fh < limit_hz);
                    if (en[h]) v.osc[h].set_freq(fh, fs_);
                    v.osc[h].renorm();
                }
                v.osc_b.set_freq(f0 * 1.0014f, fs_);
                v.osc_b.renorm();

                for (int i = 0; i < n; ++i) {
                    if (v.stage == EnvStage::Attack) {
                        v.env += v.atk_inc;
                        if (v.env >= 1.0f) { v.env = 1.0f; v.stage = EnvStage::Sustain; }
                    } else if (v.stage == EnvStage::Release) {
                        v.env *= v.rel_mul;
                        if (v.env < 1.0e-4f) { v.active = false; break; }
                    }

                    float sl = 0.0f, sr = 0.0f;
                    for (int h = 0; h < 5; ++h) {
                        if (!en[h]) continue;
                        const float s = v.osc[h].step() * kAmps[h];
                        if (h & 1) { sl += s * 0.85f; sr += s * 1.15f; }
                        else { sl += s * 1.08f; sr += s * 0.92f; }
                    }
                    const float beat = v.osc_b.step() * 0.28f;
                    const float air = air_bp_.bp(rng_.next_sym()) * (0.025f + 0.025f * mod_v);
                    const float g = v.env * v.vel_amp * 0.28f;
                    left[offset + i] += (sl + beat + air) * g;
                    right[offset + i] += (sr - beat - air) * g;
                    ++v.age;
                }
            }
            air_bp_.flush();
            offset += n;
        }
    }

private:
    enum class EnvStage : uint8_t { Attack, Sustain, Release };

    struct Voice {
        bool active = false;
        bool held = false;
        uint8_t note = 0;
        float vel_amp = 0.0f;
        float env = 0.0f;
        float atk_inc = 0.0001f;
        float rel_mul = 0.9999f;
        int age = 0;
        EnvStage stage = EnvStage::Attack;
        std::array<Phasor, 5> osc{};
        Phasor osc_b{};
    };

    Voice *allocate_voice() {
        for (auto &v : voices_) if (!v.active) return &v;
        Voice *old = &voices_[0];
        for (auto &v : voices_) if (v.age > old->age) old = &v;
        return old;
    }

    float fs_;
    Rng rng_;
    Smoother bend_{}, mod_{};
    Svf air_bp_{};
    std::array<Voice, 10> voices_{};
};

// -----------------------------------------------------------------------------
// 7. Timpani (47): tuned modal kettle drum with pitch drop & felt mallet thump
// -----------------------------------------------------------------------------
class TimpaniInstrument final : public IInstrument {
public:
    TimpaniInstrument(int sr, uint32_t seed)
        : fs_(static_cast<float>(sr)), rng_(seed) {
        bend_.set_time_ms(14.0f, fs_);
        mallet_lp_.set_cutoff(520.0f, fs_);
    }

    void note_on(uint8_t note, uint8_t velocity) override {
        Voice *v = allocate_voice();
        const float vnorm = static_cast<float>(velocity) * (1.0f / 127.0f);
        const float f0 = midi_to_hz(static_cast<float>(note));

        v->active = true;
        v->note = note;
        v->vel_amp = vel_to_amp(velocity);
        v->age = 0;
        v->base_hz = f0;
        v->drop_st = 1.1f + 1.0f * vnorm;
        v->drop_env = 1.0f;
        v->drop_mul = std::exp(-1.0f / (0.036f * fs_));
        v->mallet_env = 0.45f + 0.55f * vnorm;
        v->mallet_mul = std::exp(-1.0f / (0.0085f * fs_));

        // Kettle drum preferred-fundamental mode ratios: 1.0, 1.50, 1.98, 2.44, 2.92.
        static constexpr float kAmps[5] = {1.00f, 0.54f, 0.30f, 0.16f, 0.08f};
        static constexpr float kDecayScale[5] = {1.00f, 0.55f, 0.34f, 0.22f, 0.15f};
        const float t60_base = clampf(2.6f - (static_cast<float>(note) - 36.0f) * 0.048f, 0.9f, 3.0f);

        for (int m = 0; m < 5; ++m) {
            v->amp[m] = kAmps[m];
            v->env[m] = 1.0f;
            v->mul[m] = std::exp(-6.907755f / (t60_base * kDecayScale[m] * fs_));
            v->phase[m] = 0.0f;
        }
        v->atk_len = static_cast<int>(0.003f * fs_);
    }

    void note_off(uint8_t) override {
        // Timpani ring out naturally on short MIDI triggers.
    }

    void set_pitch_bend(float semitones) override { bend_.target = semitones; }
    void set_modulation(float) override {}

    bool is_active() const override {
        for (const auto &v : voices_) if (v.active) return true;
        return false;
    }

    void reset() override {
        for (auto &v : voices_) v = Voice{};
        mallet_lp_.reset();
    }

    void render(float *left, float *right, int frames) override {
        if (!is_active()) return;
        static constexpr float kRatios[5] = {1.0f, 1.50f, 1.98f, 2.44f, 2.92f};

        int offset = 0;
        while (offset < frames) {
            const int n = std::min(kBlock, frames - offset);
            float bend_st = 0.0f;
            for (int i = 0; i < n; ++i) bend_st = bend_.step();
            const float bend_ratio = std::pow(2.0f, bend_st * (1.0f / 12.0f));

            for (auto &v : voices_) {
                if (!v.active) continue;
                for (int i = 0; i < n; ++i) {
                    const float cur_hz = v.base_hz * bend_ratio * (1.0f + 0.05946f * v.drop_st * v.drop_env);
                    v.drop_env *= v.drop_mul;
                    const float atk = (v.age < v.atk_len)
                        ? (static_cast<float>(v.age) / static_cast<float>(v.atk_len))
                        : 1.0f;

                    float s = 0.0f;
                    for (int m = 0; m < 5; ++m) {
                        const float fm = cur_hz * kRatios[m];
                        if (fm < 0.43f * fs_) {
                            v.phase[m] += fm / fs_;
                            if (v.phase[m] >= 1.0f) v.phase[m] -= 1.0f;
                            s += std::sin(kTwoPi * v.phase[m]) * v.amp[m] * v.env[m];
                        }
                        v.env[m] *= v.mul[m];
                    }

                    const float thump = mallet_lp_.process(rng_.next_sym()) * v.mallet_env;
                    v.mallet_env *= v.mallet_mul;
                    const float out_s = (s * 0.56f + thump * 0.65f) * atk * v.vel_amp;
                    left[offset + i] += out_s;
                    right[offset + i] += out_s;
                    ++v.age;

                    if (v.env[0] < 1.0e-4f) {
                        v.active = false;
                        break;
                    }
                }
            }
            mallet_lp_.flush();
            offset += n;
        }
    }

private:
    struct Voice {
        bool active = false;
        uint8_t note = 0;
        int age = 0;
        int atk_len = 132;
        float base_hz = 100.0f;
        float vel_amp = 0.0f;
        float drop_st = 1.5f;
        float drop_env = 0.0f;
        float drop_mul = 0.999f;
        float mallet_env = 0.0f;
        float mallet_mul = 0.99f;
        std::array<float, 5> amp{}, env{}, mul{}, phase{};
    };

    Voice *allocate_voice() {
        for (auto &v : voices_) if (!v.active) return &v;
        Voice *old = &voices_[0];
        for (auto &v : voices_) if (v.age > old->age) old = &v;
        return old;
    }

    float fs_;
    Rng rng_;
    Smoother bend_{};
    OnePoleLp mallet_lp_{};
    std::array<Voice, 8> voices_{};
};

// -----------------------------------------------------------------------------
// 8. GM Percussion Kit (channel 9), recorded a little dark
//    40 snare, 49 crash, 51 ride, 46 open hi-hat, 69 cabasa (+ clean fallbacks)
// -----------------------------------------------------------------------------
class PercussionKit final : public IInstrument {
public:
    PercussionKit(int sr, uint32_t seed)
        : fs_(static_cast<float>(sr)), rng_(seed) {
        // Recorded slightly dark so cymbals and snares sit warmly inside the hall.
        kit_lp_l_.set_cutoff_q(8400.0f, 0.7f, fs_);
        kit_lp_r_.set_cutoff_q(8400.0f, 0.7f, fs_);
    }

    void note_on(uint8_t note, uint8_t velocity) override {
        Voice *v = allocate_voice();
        v->active = true;
        v->note = note;
        v->vel_amp = vel_to_amp(velocity);
        v->age = 0;
        v->env = 1.0f;
        v->env2 = 1.0f;
        v->drop_env = 1.0f;
        v->flt1.reset();
        v->flt2.reset();

        switch (note) {
            case 35: case 36: // Kick
                v->kind = Kind::Kick;
                v->pan = 0.0f;
                v->mul = std::exp(-6.9f / (0.34f * fs_));
                v->mul2 = std::exp(-6.9f / (0.012f * fs_));
                v->drop_mul = std::exp(-1.0f / (0.028f * fs_));
                v->phase[0] = 0.0f;
                v->flt1.set_cutoff_q(320.0f, 0.9f, fs_);
                break;

            case 38: case 40: // Snare
                v->kind = Kind::Snare;
                v->pan = -0.18f;
                v->mul = std::exp(-6.9f / (0.24f * fs_)); // wire rattle
                v->mul2 = std::exp(-6.9f / (0.14f * fs_)); // shell tone
                v->drop_mul = std::exp(-1.0f / (0.018f * fs_));
                v->phase[0] = v->phase[1] = 0.0f;
                v->flt1.set_cutoff_q(1850.0f, 0.8f, fs_);
                v->flt2.set_cutoff_q(3600.0f, 1.0f, fs_);
                break;

            case 42: case 44: // Closed / pedal hi-hat
                v->kind = Kind::Hat;
                v->pan = -0.28f;
                v->mul = std::exp(-6.9f / (0.085f * fs_));
                v->flt1.set_cutoff_q(6200.0f, 1.2f, fs_);
                init_metal_partials(*v, 3200.0f, 8200.0f);
                break;

            case 46: // Open hi-hat
                v->kind = Kind::Hat;
                v->pan = -0.28f;
                v->mul = std::exp(-6.9f / (0.56f * fs_));
                v->flt1.set_cutoff_q(5600.0f, 1.1f, fs_);
                init_metal_partials(*v, 2900.0f, 8400.0f);
                break;

            case 49: case 52: case 55: case 57: // Crash cymbal
                v->kind = Kind::Crash;
                v->pan = -0.42f;
                v->mul = std::exp(-6.9f / (2.6f * fs_));
                v->mul2 = std::exp(-6.9f / (0.35f * fs_));
                v->flt1.set_cutoff_q(4600.0f, 0.7f, fs_);
                v->flt2.set_cutoff_q(2200.0f, 0.8f, fs_);
                init_metal_partials(*v, 380.0f, 7600.0f);
                break;

            case 51: case 53: case 59: // Ride cymbal
                v->kind = Kind::Ride;
                v->pan = 0.38f;
                v->mul = std::exp(-6.9f / (1.55f * fs_));
                v->mul2 = std::exp(-6.9f / (0.12f * fs_)); // ping transient
                v->flt1.set_cutoff_q(5200.0f, 0.9f, fs_);
                init_metal_partials(*v, 1650.0f, 7200.0f);
                break;

            case 69: // Cabasa
                v->kind = Kind::Cabasa;
                v->pan = 0.26f;
                v->mul = std::exp(-6.9f / (0.19f * fs_));
                v->flt1.set_cutoff_q(5200.0f, 1.6f, fs_);
                break;

            case 41: case 43: case 45: case 47: case 48: case 50: // Toms
                v->kind = Kind::Tom;
                v->pan = (static_cast<float>(note) - 45.0f) * 0.08f;
                v->base_hz = midi_to_hz(static_cast<float>(note - 7));
                v->mul = std::exp(-6.9f / (0.48f * fs_));
                v->drop_mul = std::exp(-1.0f / (0.025f * fs_));
                v->phase[0] = v->phase[1] = 0.0f;
                v->flt1.set_cutoff_q(380.0f, 0.9f, fs_);
                break;

            default: // Subtle muted wood/brush fallback
                v->kind = Kind::Cabasa;
                v->pan = 0.10f;
                v->mul = std::exp(-6.9f / (0.09f * fs_));
                v->flt1.set_cutoff_q(2200.0f, 1.8f, fs_);
                break;
        }
    }

    void note_off(uint8_t) override {}
    void set_pitch_bend(float) override {}
    void set_modulation(float) override {}

    bool is_active() const override {
        for (const auto &v : voices_) if (v.active) return true;
        return false;
    }

    void reset() override {
        for (auto &v : voices_) v = Voice{};
        kit_lp_l_.reset();
        kit_lp_r_.reset();
    }

    void render(float *left, float *right, int frames) override {
        if (!is_active()) return;

        std::array<float, kBlock> tmp_l{}, tmp_r{};
        int offset = 0;
        while (offset < frames) {
            const int n = std::min(kBlock, frames - offset);
            tmp_l.fill(0.0f);
            tmp_r.fill(0.0f);

            for (auto &v : voices_) {
                if (!v.active) continue;
                const float p_ang = (v.pan * 0.5f + 0.5f) * (kPi * 0.5f);
                const float pl = std::cos(p_ang);
                const float pr = std::sin(p_ang);
                for (int m = 0; m < 8; ++m) v.osc[m].renorm();

                for (int i = 0; i < n; ++i) {
                    const float atk = (v.age < 100) ? (static_cast<float>(v.age) / 100.0f) : 1.0f;
                    float s = 0.0f;

                    switch (v.kind) {
                        case Kind::Kick: {
                            const float hz = 47.0f + 62.0f * v.drop_env;
                            v.phase[0] += hz / fs_;
                            if (v.phase[0] >= 1.0f) v.phase[0] -= 1.0f;
                            const float thump = v.flt1.lp(rng_.next_sym()) * v.env2 * 0.35f;
                            s = (std::sin(kTwoPi * v.phase[0]) * 0.85f * v.env + thump) * 0.72f;
                            v.drop_env *= v.drop_mul;
                            v.env *= v.mul;
                            v.env2 *= v.mul2;
                            break;
                        }
                        case Kind::Snare: {
                            const float hz1 = 178.0f + 56.0f * v.drop_env;
                            const float hz2 = 318.0f + 40.0f * v.drop_env;
                            v.phase[0] += hz1 / fs_; if (v.phase[0] >= 1.0f) v.phase[0] -= 1.0f;
                            v.phase[1] += hz2 / fs_; if (v.phase[1] >= 1.0f) v.phase[1] -= 1.0f;
                            const float shell = (std::sin(kTwoPi * v.phase[0]) * 0.65f +
                                                 std::sin(kTwoPi * v.phase[1]) * 0.35f) * v.env2;
                            const float n0 = rng_.next_sym();
                            const float wires = (v.flt1.bp(n0) * 0.7f + v.flt2.bp(n0) * 0.55f) * v.env;
                            s = (shell * 0.48f + wires * 0.62f) * 0.68f;
                            v.drop_env *= v.drop_mul;
                            v.env *= v.mul;
                            v.env2 *= v.mul2;
                            break;
                        }
                        case Kind::Hat: {
                            float met = 0.0f;
                            for (int m = 0; m < 6; ++m) met += v.osc[m].step();
                            const float ns = v.flt1.hp(rng_.next_sym());
                            s = (met * 0.09f + ns * 0.36f) * v.env * 0.45f;
                            v.env *= v.mul;
                            break;
                        }
                        case Kind::Crash: {
                            float met = 0.0f;
                            for (int m = 0; m < 8; ++m) met += v.osc[m].step();
                            const float n0 = rng_.next_sym();
                            const float shimmer = v.flt1.bp(n0) * 0.55f + v.flt2.bp(n0) * 0.35f * v.env2;
                            s = (met * 0.075f * (0.4f + 0.6f * v.env2) + shimmer * 0.42f) * v.env * 0.55f;
                            v.env *= v.mul;
                            v.env2 *= v.mul2;
                            break;
                        }
                        case Kind::Ride: {
                            float bell = 0.0f;
                            for (int m = 0; m < 4; ++m) bell += v.osc[m].step();
                            const float wash = v.flt1.bp(rng_.next_sym()) * 0.25f * v.env;
                            s = (bell * 0.14f * v.env2 + wash) * 0.48f;
                            v.env *= v.mul;
                            v.env2 *= v.mul2;
                            break;
                        }
                        case Kind::Cabasa: {
                            // 7 rapid metallic bead-scrape pulses simulating beads sliding across metal.
                            const float t_s = static_cast<float>(v.age) / fs_;
                            const float grain = 0.35f + 0.65f * std::fabs(std::sin(t_s * 135.0f));
                            s = v.flt1.bp(rng_.next_sym()) * grain * v.env * 0.45f;
                            v.env *= v.mul;
                            break;
                        }
                        case Kind::Tom: {
                            const float hz = v.base_hz * (1.0f + 0.40f * v.drop_env);
                            v.phase[0] += hz / fs_; if (v.phase[0] >= 1.0f) v.phase[0] -= 1.0f;
                            v.phase[1] += (hz * 1.54f) / fs_; if (v.phase[1] >= 1.0f) v.phase[1] -= 1.0f;
                            const float hit = v.flt1.lp(rng_.next_sym()) * v.drop_env * 0.25f;
                            s = (std::sin(kTwoPi * v.phase[0]) * 0.78f + std::sin(kTwoPi * v.phase[1]) * 0.22f + hit) * v.env * 0.65f;
                            v.drop_env *= v.drop_mul;
                            v.env *= v.mul;
                            break;
                        }
                    }

                    const float out_s = s * atk * v.vel_amp;
                    tmp_l[i] += out_s * pl;
                    tmp_r[i] += out_s * pr;
                    ++v.age;

                    if (v.env < 1.0e-4f) {
                        v.active = false;
                        break;
                    }
                }
                v.flt1.flush();
                v.flt2.flush();
            }

            for (int i = 0; i < n; ++i) {
                left[offset + i] += kit_lp_l_.lp(tmp_l[i]);
                right[offset + i] += kit_lp_r_.lp(tmp_r[i]);
            }
            kit_lp_l_.flush();
            kit_lp_r_.flush();
            offset += n;
        }
    }

private:
    enum class Kind : uint8_t { Kick, Snare, Hat, Crash, Ride, Cabasa, Tom };

    struct Voice {
        bool active = false;
        uint8_t note = 0;
        Kind kind = Kind::Snare;
        int age = 0;
        float pan = 0.0f;
        float base_hz = 120.0f;
        float vel_amp = 0.0f;
        float env = 0.0f, env2 = 0.0f, drop_env = 0.0f;
        float mul = 0.999f, mul2 = 0.999f, drop_mul = 0.99f;
        std::array<float, 2> phase{};
        std::array<Phasor, 8> osc{};
        Svf flt1{}, flt2{};
    };

    void init_metal_partials(Voice &v, float f_lo, float f_hi) {
        static constexpr float kRatio[8] = {1.0f, 1.342f, 1.671f, 1.933f, 2.317f, 2.741f, 3.319f, 4.103f};
        const float span = f_hi - f_lo;
        for (int m = 0; m < 8; ++m) {
            const float f = std::min(0.43f * fs_, f_lo + span * (kRatio[m] / 4.2f) * (0.94f + 0.12f * rng_.next_f01()));
            v.osc[m].set_freq(f, fs_);
            v.osc[m].reset(rng_.next_f01() * kTwoPi);
        }
    }

    Voice *allocate_voice() {
        for (auto &v : voices_) if (!v.active) return &v;
        Voice *old = &voices_[0];
        for (auto &v : voices_) if (v.age > old->age) old = &v;
        return old;
    }

    float fs_;
    Rng rng_;
    Svf kit_lp_l_{}, kit_lp_r_{};
    std::array<Voice, 16> voices_{};
};

// -----------------------------------------------------------------------------
// 9. Natural Stereo Concert Hall (pre-delay 14 ms, 4 diffusers, 8-line modulated FDN)
//    RT60 = 2.15 s low/mid, darkening cleanly to 0.55 s at Nyquist (no metallic ring).
// -----------------------------------------------------------------------------
class HallReverb {
public:
    explicit HallReverb(int sr, uint32_t seed)
        : fs_(static_cast<float>(sr)) {
        Rng rng(seed);
        // 14 ms pre-delay (< 20 ms requirement).
        pre_l_.assign(static_cast<size_t>(0.014f * fs_), 0.0f);
        pre_r_.assign(static_cast<size_t>(0.014f * fs_) + 23, 0.0f);

        static constexpr int kDiffLen[4] = {181, 277, 409, 541};
        static constexpr float kDiffG[4] = {0.58f, 0.56f, 0.54f, 0.52f};
        for (int i = 0; i < 4; ++i) {
            diff_l_[i].buf.assign(kDiffLen[i], 0.0f);
            diff_r_[i].buf.assign(kDiffLen[i] + 17 + i * 5, 0.0f);
            diff_l_[i].g = kDiffG[i];
            diff_r_[i].g = kDiffG[i];
        }

        // Prime delay lengths (24..69 ms) with small headroom for smooth chorus modulation.
        static constexpr int kBaseLen[8] = {1069, 1277, 1483, 1721, 1997, 2311, 2659, 3041};
        static constexpr float kLfoHz[8] = {0.23f, 0.31f, 0.37f, 0.43f, 0.51f, 0.57f, 0.63f, 0.71f};
        constexpr float rt_dc = 2.15f;
        constexpr float rt_nyq = 0.55f;

        for (int i = 0; i < 8; ++i) {
            const int L = kBaseLen[i];
            lines_[i].base_len = L;
            lines_[i].buf.assign(L + 48, 0.0f);
            const float g_dc = std::pow(10.0f, -3.0f * static_cast<float>(L) / (rt_dc * fs_));
            const float g_hi = std::pow(10.0f, -3.0f * static_cast<float>(L) / (rt_nyq * fs_));
            const float r = g_hi / g_dc;
            lines_[i].gain = g_dc;
            lines_[i].lp_p = (1.0f - r) / (1.0f + r);
            lines_[i].lfo.set_freq(kLfoHz[i] * 8.0f, fs_); // Stepped once every 8 samples.
            lines_[i].lfo.reset(rng.next_f01() * kTwoPi);
            lines_[i].mod_depth = 10.0f + static_cast<float>(i) * 1.1f; // ~0.23..0.40 ms
        }

        hp_l_.set_hp(140.0f, 0.707f, fs_);
        hp_r_.set_hp(140.0f, 0.707f, fs_);
    }

    void process(float in_l, float in_r, float &out_l, float &out_r) {
        // Pre-delay.
        float xl = pre_l_[pre_il_]; pre_l_[pre_il_] = in_l;
        if (++pre_il_ >= static_cast<int>(pre_l_.size())) pre_il_ = 0;
        float xr = pre_r_[pre_ir_]; pre_r_[pre_ir_] = in_r;
        if (++pre_ir_ >= static_cast<int>(pre_r_.size())) pre_ir_ = 0;

        // Series all-pass input diffusion smears attacks into a dense cloud without slap echoes.
        for (int i = 0; i < 4; ++i) {
            xl = diff_l_[i].process(xl);
            xr = diff_r_[i].process(xr);
        }

        // Update modulation offsets every 8 samples (smooth linear interpolation in between).
        if ((sample_cnt_ & 7) == 0) {
            for (int i = 0; i < 8; ++i) {
                const float target_d = static_cast<float>(lines_[i].base_len) + lines_[i].lfo.step() * lines_[i].mod_depth;
                lines_[i].d_step = (target_d - lines_[i].cur_d) * 0.125f;
            }
            if ((sample_cnt_ & 63) == 0) {
                for (int i = 0; i < 8; ++i) lines_[i].lfo.renorm();
            }
        }
        ++sample_cnt_;

        std::array<float, 8> y{};
        for (int i = 0; i < 8; ++i) {
            auto &ln = lines_[i];
            const int cap = static_cast<int>(ln.buf.size());
            if (ln.cur_d <= 0.0f) ln.cur_d = static_cast<float>(ln.base_len);
            ln.cur_d += ln.d_step;

            float rpos = static_cast<float>(ln.w) - ln.cur_d;
            while (rpos < 0.0f) rpos += static_cast<float>(cap);
            const int idx0 = static_cast<int>(rpos);
            const float frac = rpos - static_cast<float>(idx0);
            const int idx1 = (idx0 + 1 >= cap) ? 0 : (idx0 + 1);
            const float raw = ln.buf[idx0] + frac * (ln.buf[idx1] - ln.buf[idx0]);

            // Jot absorptive one-pole damping filter (highs die faster than lows).
            ln.lp_z = (1.0f - ln.lp_p) * raw + ln.lp_p * ln.lp_z;
            y[i] = flush_denormal(ln.lp_z * ln.gain);
        }

        // Fast Walsh-Hadamard Transform (orthonormal 8x8 mixing via 24 adds/subs).
        std::array<float, 8> h = y;
        for (int i = 0; i < 8; i += 2) {
            const float a = h[i], b = h[i + 1];
            h[i] = a + b; h[i + 1] = a - b;
        }
        for (int i = 0; i < 8; i += 4) {
            for (int j = 0; j < 2; ++j) {
                const float a = h[i + j], b = h[i + j + 2];
                h[i + j] = a + b; h[i + j + 2] = a - b;
            }
        }
        for (int j = 0; j < 4; ++j) {
            const float a = h[j], b = h[j + 4];
            h[j] = a + b; h[j + 4] = a - b;
        }
        constexpr float kNorm = 0.35355339f; // 1 / sqrt(8)

        const std::array<float, 8> inj = {xl, xr, -xl, xr, xl * 0.7f, -xr * 0.7f, -xl * 0.7f, xr * 0.7f};
        for (int i = 0; i < 8; ++i) {
            auto &ln = lines_[i];
            ln.buf[ln.w] = flush_denormal(inj[i] * 0.5f + h[i] * kNorm);
            ln.w = (ln.w + 1 >= static_cast<int>(ln.buf.size())) ? 0 : (ln.w + 1);
        }

        const float wl = (y[0] - y[1] + y[2] - y[3] + y[4] - y[5] + y[6] - y[7]) * 0.28f;
        const float wr = (y[0] + y[1] - y[2] - y[3] + y[4] + y[5] - y[6] - y[7]) * 0.28f;
        out_l = hp_l_.process(wl);
        out_r = hp_r_.process(wr);
    }

    void flush_states() {
        for (int i = 0; i < 8; ++i) lines_[i].lp_z = flush_denormal(lines_[i].lp_z);
        hp_l_.flush();
        hp_r_.flush();
    }

private:
    struct AllPass {
        std::vector<float> buf;
        int idx = 0;
        float g = 0.55f;

        float process(float x) {
            const float d = buf[idx];
            const float y = -g * x + d;
            buf[idx] = flush_denormal(x + g * y);
            idx = (idx + 1 >= static_cast<int>(buf.size())) ? 0 : (idx + 1);
            return y;
        }
    };

    struct Line {
        std::vector<float> buf;
        int base_len = 1000;
        int w = 0;
        float gain = 0.85f;
        float lp_p = 0.2f;
        float lp_z = 0.0f;
        float cur_d = 0.0f;
        float d_step = 0.0f;
        float mod_depth = 10.0f;
        Phasor lfo{};
    };

    float fs_;
    std::vector<float> pre_l_, pre_r_;
    int pre_il_ = 0, pre_ir_ = 0;
    std::array<AllPass, 4> diff_l_{}, diff_r_{};
    std::array<Line, 8> lines_{};
    Biquad hp_l_{}, hp_r_{};
    int sample_cnt_ = 0;
};

// -----------------------------------------------------------------------------
// 10. ITU-R BS.1770-4 Integrated Loudness (LUFS) @ 44100 Hz
// -----------------------------------------------------------------------------
static float measure_lufs(const std::vector<float> &l, const std::vector<float> &r, size_t count) {
    if (count < 4410) return -70.0f;

    // Exact pre-warped bilinear BS.1770-4 K-weighting coefficients at 44100 Hz.
    Biquad s1_l, s1_r, s2_l, s2_r;
    s1_l.set_coeffs(1.53084123005f, -2.650979995155f, 1.169079079922f, -1.663655113256f, 0.712595428073f);
    s1_r = s1_l;
    s2_l.set_coeffs(0.994592177354f, -1.989184354708f, 0.994592177354f, -1.98916967363f, 0.989199035787f);
    s2_r = s2_l;

    // 400 ms blocks, 75% overlap (100 ms step).
    constexpr size_t kSub = 4410; // 100 ms
    const size_t n_sub = count / kSub;
    if (n_sub < 4) return -70.0f;

    std::vector<double> sub_ms(n_sub, 0.0);
    for (size_t s = 0; s < n_sub; ++s) {
        double acc = 0.0;
        const size_t base = s * kSub;
        for (size_t i = 0; i < kSub; ++i) {
            const float kl = s2_l.process(s1_l.process(l[base + i]));
            const float kr = s2_r.process(s1_r.process(r[base + i]));
            acc += static_cast<double>(kl) * kl + static_cast<double>(kr) * kr;
        }
        sub_ms[s] = acc / static_cast<double>(kSub);
    }

    const size_t n_blk = n_sub - 3;
    std::vector<double> blk_ms(n_blk, 0.0);
    double abs_sum = 0.0;
    size_t abs_cnt = 0;
    const double abs_gate = std::pow(10.0, (-70.0 + 0.691) / 10.0);

    for (size_t b = 0; b < n_blk; ++b) {
        const double z = 0.25 * (sub_ms[b] + sub_ms[b + 1] + sub_ms[b + 2] + sub_ms[b + 3]);
        blk_ms[b] = z;
        if (z > abs_gate) {
            abs_sum += z;
            ++abs_cnt;
        }
    }
    if (abs_cnt == 0) return -70.0f;

    const double rel_lufs = -0.691 + 10.0 * std::log10(abs_sum / static_cast<double>(abs_cnt)) - 10.0;
    const double rel_gate = std::pow(10.0, (rel_lufs + 0.691) / 10.0);

    double rel_sum = 0.0;
    size_t rel_cnt = 0;
    for (double z : blk_ms) {
        if (z > abs_gate && z > rel_gate) {
            rel_sum += z;
            ++rel_cnt;
        }
    }
    if (rel_cnt == 0) return -70.0f;
    return static_cast<float>(-0.691 + 10.0 * std::log10(rel_sum / static_cast<double>(rel_cnt)));
}

// Gentle stereo bus compressor (threshold -16 dB, ratio 2.5:1, soft knee 6 dB).
static void apply_bus_compressor(std::vector<float> &l, std::vector<float> &r, bool loop) {
    const size_t n = l.size();
    if (n == 0) return;

    const float atk = std::exp(-1.0f / (0.015f * static_cast<float>(kRate)));
    const float rel = std::exp(-1.0f / (0.180f * static_cast<float>(kRate)));
    constexpr float thresh_db = -16.0f;
    constexpr float knee_db = 6.0f;
    constexpr float ratio = 2.5f;
    const float slope = 1.0f - 1.0f / ratio;

    auto compute_gain = [&](float peak) -> float {
        const float db = 20.0f * std::log10(std::max(peak, 1.0e-6f));
        float gr_db = 0.0f;
        const float half_k = knee_db * 0.5f;
        if (db > thresh_db + half_k) {
            gr_db = slope * (db - thresh_db);
        } else if (db > thresh_db - half_k) {
            const float x = db - thresh_db + half_k;
            gr_db = slope * (x * x) / (2.0f * knee_db);
        }
        return std::pow(10.0f, -gr_db / 20.0f);
    };

    float env = 0.0f;
    // Pre-roll last 0.5 s through envelope detector so loop seam stays smooth.
    if (loop) {
        const size_t pre = std::min(n, static_cast<size_t>(kRate / 2));
        for (size_t i = n - pre; i < n; ++i) {
            const float pk = std::max(std::fabs(l[i]), std::fabs(r[i]));
            env = (pk > env) ? (atk * env + (1.0f - atk) * pk) : (rel * env + (1.0f - rel) * pk);
        }
    }

    for (size_t i = 0; i < n; ++i) {
        const float pk = std::max(std::fabs(l[i]), std::fabs(r[i]));
        env = (pk > env) ? (atk * env + (1.0f - atk) * pk) : (rel * env + (1.0f - rel) * pk);
        const float g = compute_gain(env);
        l[i] *= g;
        r[i] *= g;
    }
}

// 5 ms lookahead stereo limiter clamped hard at -1.0 dBFS with circular wrap for loops.
static void apply_lookahead_limiter(std::vector<float> &l, std::vector<float> &r, bool loop) {
    const size_t n = l.size();
    if (n == 0) return;

    const size_t win = std::min(n, static_cast<size_t>(0.005f * static_cast<float>(kRate))); // 220 samples
    const float rel = std::exp(-1.0f / (0.065f * static_cast<float>(kRate)));

    std::vector<float> gain(n, 1.0f);
    // Compute raw instantaneous gain required for peaks within +/-win/2 using sliding max via ring.
    // Fast two-pass forward/backward envelope yields smooth attack and natural release without clipping.
    float g = 1.0f;
    for (size_t i = 0; i < n; ++i) {
        const float pk = std::max(std::fabs(l[i]), std::fabs(r[i]));
        const float target = (pk > kLimiterCeiling) ? (kLimiterCeiling / pk) : 1.0f;
        g = std::min(target, g + (1.0f - rel) * (1.0f - g));
        gain[i] = g;
    }
    // Backward attack lookahead ramp over `win` samples so limiting starts before the peak arrives.
    const float atk_step = 1.0f / static_cast<float>(std::max<size_t>(1, win));
    for (size_t i = n; i > 0; --i) {
        const size_t idx = i - 1;
        const size_t next = (idx + 1 < n) ? (idx + 1) : (loop ? 0 : idx);
        gain[idx] = std::min(gain[idx], gain[next] + atk_step);
    }
    if (loop && n > 1) {
        for (size_t k = 0; k < win; ++k) {
            const size_t idx = n - 1 - k;
            const size_t next = (idx + 1 < n) ? (idx + 1) : 0;
            gain[idx] = std::min(gain[idx], gain[next] + atk_step);
        }
    }

    for (size_t i = 0; i < n; ++i) {
        const float gg = gain[i];
        l[i] = clampf(sanitize(l[i] * gg), -kLimiterCeiling, kLimiterCeiling);
        r[i] = clampf(sanitize(r[i] * gg), -kLimiterCeiling, kLimiterCeiling);
    }
}

struct ChannelState {
    uint8_t program = 0;
    uint8_t active_prog = 0;
    InstrumentId active_id = InstrumentId::Piano;
    bool has_pan_cc = false;
    bool sustain_pedal = false;
    Smoother vol{};
    Smoother expr{};
    Smoother pan{};
    Smoother rev_send{};
    float bend_semitones = 0.0f;
    float mod01 = 0.0f;
    std::array<bool, 128> held_notes{};
    std::array<bool, 128> sustained_notes{};
    std::unordered_map<uint8_t, std::unique_ptr<IInstrument>> slots;
    IInstrument *current = nullptr;
};

inline void send_cc_gain(ChannelState &ch, uint8_t cc, uint8_t val) {
    const float v = static_cast<float>(val) * (1.0f / 127.0f);
    switch (cc) {
        case 1: // Modulation
            ch.mod01 = v;
            for (auto &kv : ch.slots) kv.second->set_modulation(v);
            break;
        case 7: // Channel volume, on the General MIDI curve (v * v) of the synthesizers the tunes were written for: the
                // instruments the tunes keep quiet stay as far behind the others as they were
            ch.vol.target = v * v;
            break;
        case 10: // Pan overrides default orchestral placement
            ch.has_pan_cc = true;
            ch.pan.target = clampf((static_cast<float>(val) - 64.0f) * (1.0f / 63.0f), -1.0f, 1.0f);
            break;
        case 11: // Expression
            ch.expr.target = v * v;
            break;
        case 64: // Sustain pedal
            if (val >= 64) {
                ch.sustain_pedal = true;
            } else {
                ch.sustain_pedal = false;
                for (int note = 0; note < 128; ++note) {
                    if (ch.sustained_notes[note] && !ch.held_notes[note]) {
                        ch.sustained_notes[note] = false;
                        for (auto &kv : ch.slots) kv.second->note_off(static_cast<uint8_t>(note));
                    }
                }
            }
            break;
        case 91: // Reverb send
            ch.rev_send.target = 0.08f + 0.36f * v;
            break;
        case 120: // All sound off
            for (auto &kv : ch.slots) kv.second->reset();
            ch.held_notes.fill(false);
            ch.sustained_notes.fill(false);
            break;
        case 121: // Reset controllers
            ch.mod01 = 0.0f;
            ch.expr.target = 1.0f;
            ch.bend_semitones = 0.0f;
            ch.sustain_pedal = false;
            for (auto &kv : ch.slots) {
                kv.second->set_modulation(0.0f);
                kv.second->set_pitch_bend(0.0f);
            }
            break;
        case 123: // All notes off
            for (int note = 0; note < 128; ++note) {
                if (ch.held_notes[note] || ch.sustained_notes[note]) {
                    ch.held_notes[note] = false;
                    ch.sustained_notes[note] = false;
                    for (auto &kv : ch.slots) kv.second->note_off(static_cast<uint8_t>(note));
                }
            }
            break;
        default:
            break;
    }
}

} // namespace

InstrumentId gm_program_to_instrument(uint8_t program, uint8_t channel) {
    if (channel == 9) return InstrumentId::Percussion;
    switch (program) {
        case 0: case 1: case 2:
        case 3: case 4: case 5: case 6: case 7:
            return InstrumentId::Piano;
        case 46:
            return InstrumentId::Harp;
        case 47:
            return InstrumentId::Timpani;
        case 48:
            return InstrumentId::StringEnsemble;
        case 60:
            return InstrumentId::Horn;
        case 57:
            return InstrumentId::Trombone;
        case 43:
            return InstrumentId::Contrabass;
        case 42:
            return InstrumentId::Cello;
        case 54:
            return InstrumentId::SynthVoice;
        case 45:
            return InstrumentId::Pizzicato;
        case 71:
            return InstrumentId::Clarinet;
        case 56:
            return InstrumentId::Trumpet;
        case 92:
            return InstrumentId::BowedGlass;
        case 68:
            return InstrumentId::Oboe;
        case 40:
            return InstrumentId::Violin;
        default:
            break;
    }
    // Nearest-family fallback for any unmapped GM program.
    if (program >= 8 && program <= 15) return InstrumentId::Harp;
    if (program >= 16 && program <= 23) return InstrumentId::BowedGlass;
    if (program >= 24 && program <= 31) return InstrumentId::Harp;
    if (program >= 32 && program <= 39) return InstrumentId::Contrabass;
    if (program == 41) return InstrumentId::Violin;
    if (program == 44) return InstrumentId::StringEnsemble;
    if (program >= 49 && program <= 51) return InstrumentId::StringEnsemble;
    if (program >= 52 && program <= 55) return InstrumentId::SynthVoice;
    if (program == 58) return InstrumentId::Trombone;
    if (program >= 59 && program <= 63) return InstrumentId::Horn;
    if (program >= 64 && program <= 67) return InstrumentId::Clarinet;
    if (program >= 69 && program <= 70) return InstrumentId::Oboe;
    if (program >= 72 && program <= 79) return InstrumentId::Clarinet;
    if (program >= 80 && program <= 87) return InstrumentId::SynthVoice;
    if (program >= 88 && program <= 95) return InstrumentId::BowedGlass;
    if (program >= 112 && program <= 119) return InstrumentId::Timpani;
    return InstrumentId::StringEnsemble;
}

float default_instrument_pan(InstrumentId id) {
    switch (id) {
        case InstrumentId::Violin:         return -0.52f;
        case InstrumentId::Harp:           return -0.48f;
        case InstrumentId::Piano:          return -0.34f;
        case InstrumentId::Horn:           return -0.28f;
        case InstrumentId::Oboe:           return -0.20f;
        case InstrumentId::StringEnsemble: return -0.18f;
        case InstrumentId::Timpani:        return -0.12f;
        case InstrumentId::SynthVoice:     return  0.00f;
        case InstrumentId::BowedGlass:     return  0.00f;
        case InstrumentId::Percussion:     return  0.00f;
        case InstrumentId::Clarinet:       return  0.16f;
        case InstrumentId::Pizzicato:      return  0.18f;
        case InstrumentId::Cello:          return  0.30f;
        case InstrumentId::Trumpet:        return  0.34f;
        case InstrumentId::Trombone:       return  0.42f;
        case InstrumentId::Contrabass:     return  0.52f;
        default:                           return  0.00f;
    }
}

// The glass pad holds one very high note for most of a minute under water, at nearly full volume in the file: piercing with
// this sound. It belongs far behind the others, as do the highest notes of the choir that go with it. (The driver's own
// level for it and the volume curve already take it 4 dB down.)
static float balance_of(InstrumentId id) { return id == InstrumentId::BowedGlass ? 0.19f : 1.0f; }
static uint8_t soften(InstrumentId id, uint8_t note, uint8_t velocity) {
    return id == InstrumentId::SynthVoice && note > 78 ? static_cast<uint8_t>((velocity + 1) / 2) : velocity;
}

std::unique_ptr<IInstrument> make_synth_instrument(InstrumentId id, int sample_rate, uint32_t seed) {
    switch (id) {
        case InstrumentId::StringEnsemble:
        case InstrumentId::Cello:
        case InstrumentId::Contrabass:
        case InstrumentId::Violin:
            return std::make_unique<StringSection>(id, sample_rate, seed);
        case InstrumentId::Harp:
        case InstrumentId::Pizzicato:
        case InstrumentId::Piano:
            return std::make_unique<PluckedStringInstrument>(id, sample_rate, seed);
        case InstrumentId::Horn:
        case InstrumentId::Trombone:
        case InstrumentId::Trumpet:
            return std::make_unique<BrassSection>(id, sample_rate, seed);
        case InstrumentId::Clarinet:
        case InstrumentId::Oboe:
            return std::make_unique<WoodwindInstrument>(id, sample_rate, seed);
        case InstrumentId::SynthVoice:
            return std::make_unique<SynthVoiceInstrument>(sample_rate, seed);
        case InstrumentId::BowedGlass:
            return std::make_unique<BowedGlassInstrument>(sample_rate, seed);
        case InstrumentId::Timpani:
            return std::make_unique<TimpaniInstrument>(sample_rate, seed);
        case InstrumentId::Percussion:
            return std::make_unique<PercussionKit>(sample_rate, seed);
        default:
            return std::make_unique<StringSection>(InstrumentId::StringEnsemble, sample_rate, seed);
    }
}

MusicPcm render_music(
    const std::vector<MusicEvent> &events,
    double length,
    bool loop,
    uint32_t seed,
    const std::atomic<bool> *stop,
    Orchestra *orchestra
) {
    MusicPcm out;
    out.rate = kRate;

    if (length <= 0.0 || (stop && stop->load(std::memory_order_relaxed))) {
        return out;
    }

    const size_t body_frames = static_cast<size_t>(std::max<int64_t>(1, std::llround(length * static_cast<double>(kRate))));
    const size_t tail_frames = static_cast<size_t>((loop ? 4.0 : 5.0) * static_cast<double>(kRate));
    const size_t total_frames = body_frames + tail_frames;

    // Initialize 16 MIDI channels and pre-instantiate all instruments seen in events
    // so the real-time render loop performs zero heap allocations.
    std::array<ChannelState, 16> channels{};
    for (int c = 0; c < 16; ++c) {
        auto &ch = channels[c];
        ch.vol.set_time_ms(8.0f, static_cast<float>(kRate));
        ch.expr.set_time_ms(8.0f, static_cast<float>(kRate));
        ch.pan.set_time_ms(10.0f, static_cast<float>(kRate));
        ch.rev_send.set_time_ms(15.0f, static_cast<float>(kRate));
        ch.vol.snap((100.0f / 127.0f) * (100.0f / 127.0f)); // GM default CC7 = 100
        ch.expr.snap(1.0f);
        ch.rev_send.snap(0.08f + 0.36f * (40.0f / 127.0f)); // GM default CC91 = 40
        ch.active_id = gm_program_to_instrument(0, static_cast<uint8_t>(c));
        ch.pan.snap(default_instrument_pan(ch.active_id));
        ch.held_notes.fill(false);
        ch.sustained_notes.fill(false);
    }

    auto ensure_slot = [&](int c, uint8_t prog) -> IInstrument * {
        auto &ch = channels[c];
        auto it = ch.slots.find(prog);
        if (it != ch.slots.end()) return it->second.get();
        const InstrumentId id = gm_program_to_instrument(prog, static_cast<uint8_t>(c));
        const uint32_t s = mix_seed(seed, static_cast<uint32_t>(c * 256 + prog + 1));
        auto inst = orchestra && orchestra->has(id) ? make_recorded_instrument(*orchestra, id, kRate) : make_synth_instrument(id, kRate, s);
        inst->set_pitch_bend(ch.bend_semitones);
        inst->set_modulation(ch.mod01);
        IInstrument *ptr = inst.get();
        ch.slots.emplace(prog, std::move(inst));
        return ptr;
    };

    // Nobody plays before the first program change of a channel, if it has one.
    std::array<bool, 16> has_program{};
    for (const auto &ev : events) has_program[ev.channel & 15] |= ev.kind == 12;
    for (int c = 0; c < 16; ++c) {
        if (!has_program[c]) channels[c].current = ensure_slot(c, 0);
    }
    std::vector<float> note_length(events.size(), 1.0f);
    std::array<std::array<int, 128>, 16> sounding;
    for (auto &notes : sounding) notes.fill(-1);
    for (size_t i = 0; i < events.size(); ++i) {
        const auto &ev = events[i];
        if (ev.kind != 8 && ev.kind != 9) continue;
        int &open = sounding[ev.channel & 15][ev.a & 127];
        if (open >= 0) note_length[open] = static_cast<float>(ev.time - events[open].time);
        open = ev.kind == 9 && ev.b ? static_cast<int>(i) : -1;
    }
    for (const auto &ev : events) {
        const int c = ev.channel & 0x0F;
        if (ev.kind == 12) {
            ensure_slot(c, ev.a);
        }
    }

    std::vector<float> mix_l(total_frames, 0.0f);
    std::vector<float> mix_r(total_frames, 0.0f);
    HallReverb hall(kRate, mix_seed(seed, 0x48414C4Cu));

    std::array<float, kBlock> ch_l{}, ch_r{}, rev_in_l{}, rev_in_r{};
    size_t ev_idx = 0;
    const size_t ev_cnt = events.size();
    bool released_at_end = false;

    size_t frame = 0;
    while (frame < total_frames) {
        if (stop && stop->load(std::memory_order_relaxed)) {
            return MusicPcm{};
        }

        // Dispatch events whose sample timestamp is <= current frame.
        while (ev_idx < ev_cnt && events[ev_idx].time < length) {
            const size_t ev_frame = static_cast<size_t>(std::max<int64_t>(0, std::llround(events[ev_idx].time * static_cast<double>(kRate))));
            if (ev_frame > frame) break;

            const auto &ev = events[ev_idx++];
            const int c = ev.channel & 0x0F;
            auto &ch = channels[c];

            switch (ev.kind) {
                case 12: // Program change
                    ch.program = ev.a;
                    ch.active_prog = ev.a;
                    ch.active_id = gm_program_to_instrument(ev.a, static_cast<uint8_t>(c));
                    ch.current = ch.slots[ev.a].get();
                    if (!ch.has_pan_cc) {
                        ch.pan.target = default_instrument_pan(ch.active_id);
                    }
                    break;
                case 9: // Note on (velocity 0 acts as note off)
                    if (ev.b > 0) {
                        ch.held_notes[ev.a & 0x7F] = true;
                        if (ch.current) {
                            ch.current->set_note_length(note_length[ev_idx - 1]);
                            ch.current->note_on(ev.a & 0x7F, soften(ch.active_id, ev.a & 0x7F, ev.b & 0x7F));
                        }
                    } else {
                        const uint8_t note = ev.a & 0x7F;
                        ch.held_notes[note] = false;
                        if (ch.sustain_pedal) {
                            ch.sustained_notes[note] = true;
                        } else {
                            for (auto &kv : ch.slots) kv.second->note_off(note);
                        }
                    }
                    break;
                case 8: { // Note off
                    const uint8_t note = ev.a & 0x7F;
                    ch.held_notes[note] = false;
                    if (ch.sustain_pedal) {
                        ch.sustained_notes[note] = true;
                    } else {
                        for (auto &kv : ch.slots) kv.second->note_off(note);
                    }
                    break;
                }
                case 11: // Controller
                    send_cc_gain(ch, ev.a, ev.b);
                    break;
                case 14: { // Pitch bend (+/-2 semitones, 14-bit signed around 8192)
                    const int raw14 = (static_cast<int>(ev.a & 0x7F)) | (static_cast<int>(ev.b & 0x7F) << 7);
                    const float norm = static_cast<float>(raw14 - 8192) * (1.0f / 8192.0f);
                    ch.bend_semitones = clampf(norm * 2.0f, -2.0f, 2.0f);
                    for (auto &kv : ch.slots) kv.second->set_pitch_bend(ch.bend_semitones);
                    break;
                }
                default:
                    break;
            }
        }

        // Release any still-held sustained notes cleanly at the end of `length` so tails ring into loop/outro.
        if (!released_at_end && frame >= body_frames) {
            released_at_end = true;
            for (int c = 0; c < 16; ++c) {
                auto &ch = channels[c];
                ch.sustain_pedal = false;
                for (int note = 0; note < 128; ++note) {
                    if (ch.held_notes[note] || ch.sustained_notes[note]) {
                        ch.held_notes[note] = false;
                        ch.sustained_notes[note] = false;
                        for (auto &kv : ch.slots) kv.second->note_off(static_cast<uint8_t>(note));
                    }
                }
            }
        }

        // Bound block size so upcoming events land sample-accurately.
        int n = static_cast<int>(std::min<size_t>(kBlock, total_frames - frame));
        if (!released_at_end && frame < body_frames) {
            n = static_cast<int>(std::min<size_t>(n, body_frames - frame));
        }
        if (ev_idx < ev_cnt && events[ev_idx].time < length) {
            const size_t ev_frame = static_cast<size_t>(std::max<int64_t>(0, std::llround(events[ev_idx].time * static_cast<double>(kRate))));
            if (ev_frame > frame) {
                n = static_cast<int>(std::min<size_t>(n, ev_frame - frame));
            }
        }

        rev_in_l.fill(0.0f);
        rev_in_r.fill(0.0f);

        for (int c = 0; c < 16; ++c) {
            auto &ch = channels[c];
            bool any_active = false;
            for (auto &kv : ch.slots) {
                if (kv.second->is_active()) { any_active = true; break; }
            }
            if (!any_active) {
                for (int i = 0; i < n; ++i) {
                    (void)ch.vol.step(); (void)ch.expr.step(); (void)ch.pan.step(); (void)ch.rev_send.step();
                }
                continue;
            }

            ch_l.fill(0.0f);
            ch_r.fill(0.0f);
            for (auto &kv : ch.slots) {
                if (kv.second->is_active()) {
                    kv.second->render(ch_l.data(), ch_r.data(), n);
                }
            }

            const float level = balance_of(ch.active_id);
            for (int i = 0; i < n; ++i) {
                const float g = ch.vol.step() * ch.expr.step() * level;
                const float pan_v = ch.pan.step();
                const float rs = ch.rev_send.step();
                const float p_ang = (pan_v * 0.5f + 0.5f) * (kPi * 0.5f);
                const float gl = std::cos(p_ang) * g;
                const float gr = std::sin(p_ang) * g;

                const float sl = ch_l[i] * gl;
                const float sr = ch_r[i] * gr;
                mix_l[frame + i] += sl;
                mix_r[frame + i] += sr;
                rev_in_l[i] += sl * rs;
                rev_in_r[i] += sr * rs;
            }
        }

        // Run shared natural concert hall.
        for (int i = 0; i < n; ++i) {
            float wl = 0.0f, wr = 0.0f;
            hall.process(rev_in_l[i], rev_in_r[i], wl, wr);
            mix_l[frame + i] += wl;
            mix_r[frame + i] += wr;
        }
        hall.flush_states();

        frame += static_cast<size_t>(n);
    }

    if (stop && stop->load(std::memory_order_relaxed)) {
        return MusicPcm{};
    }

    // Smooth fade-out at end of rendered tail so neither loop fold nor non-loop ending truncates abruptly.
    const size_t tail_fade = std::min(tail_frames, static_cast<size_t>(0.040f * static_cast<float>(kRate)));
    for (size_t i = 0; i < tail_fade; ++i) {
        const float env = static_cast<float>(tail_fade - 1 - i) / static_cast<float>(tail_fade);
        const size_t idx = total_frames - tail_fade + i;
        mix_l[idx] *= env;
        mix_r[idx] *= env;
    }

    size_t out_frames = total_frames;
    if (loop) {
        // Fold everything still ringing past `length` onto the start (wrapping modulo body_frames for short loops).
        for (size_t i = 0; i < tail_frames; ++i) {
            const size_t dst = i % body_frames;
            mix_l[dst] += mix_l[body_frames + i];
            mix_r[dst] += mix_r[body_frames + i];
        }
        mix_l.resize(body_frames);
        mix_r.resize(body_frames);
        out_frames = body_frames;
    }

    // 30 Hz high-pass filter on the stereo bus (pre-rolled on loop tail for seamless phase across wrap).
    Biquad hpf_l, hpf_r;
    hpf_l.set_hp(30.0f, 0.70710678f, static_cast<float>(kRate));
    hpf_r = hpf_l;
    if (loop) {
        const size_t pre = std::min(out_frames, static_cast<size_t>(8192));
        for (size_t i = out_frames - pre; i < out_frames; ++i) {
            (void)hpf_l.process(mix_l[i]);
            (void)hpf_r.process(mix_r[i]);
        }
    }
    for (size_t i = 0; i < out_frames; ++i) {
        mix_l[i] = sanitize(hpf_l.process(mix_l[i]));
        mix_r[i] = sanitize(hpf_r.process(mix_r[i]));
    }

    // Loudness normalization to ~ -20 LUFS before compression.
    constexpr float kTargetLufs = -20.0f;
    const float lufs1 = measure_lufs(mix_l, mix_r, loop ? out_frames : body_frames);
    if (lufs1 > -65.0f) {
        const float gain1 = std::pow(10.0f, clampf(kTargetLufs - lufs1, -24.0f, 24.0f) / 20.0f);
        for (size_t i = 0; i < out_frames; ++i) {
            mix_l[i] *= gain1;
            mix_r[i] *= gain1;
        }
    }

    // Gentle stereo bus compression.
    apply_bus_compressor(mix_l, mix_r, loop);

    // Final LUFS trim to sit cleanly around -20 LUFS.
    const float lufs2 = measure_lufs(mix_l, mix_r, loop ? out_frames : body_frames);
    if (lufs2 > -65.0f) {
        const float gain2 = std::pow(10.0f, clampf(kTargetLufs - lufs2, -12.0f, 12.0f) / 20.0f);
        for (size_t i = 0; i < out_frames; ++i) {
            mix_l[i] *= gain2;
            mix_r[i] *= gain2;
        }
    }

    // Clean lookahead limiter at -1.0 dBFS.
    apply_lookahead_limiter(mix_l, mix_r, loop);

    if (stop && stop->load(std::memory_order_relaxed)) {
        return MusicPcm{};
    }

    // Convert to 16-bit interleaved stereo PCM with TPDF dither.
    Rng dither_rng(mix_seed(seed, 0xD174E7u));
    out.frames.resize(out_frames * 2);
    constexpr int kMaxInt16 = 29204; // round(0.89125094 * 32767) = exact -1.0 dBFS ceiling.
    for (size_t i = 0; i < out_frames; ++i) {
        const float dl = dither_rng.next_f01() - dither_rng.next_f01();
        const float dr = dither_rng.next_f01() - dither_rng.next_f01();
        const int il = static_cast<int>(std::lround(mix_l[i] * 32767.0f + dl));
        const int ir = static_cast<int>(std::lround(mix_r[i] * 32767.0f + dr));
        out.frames[i * 2]     = static_cast<int16_t>(std::clamp(il, -kMaxInt16, kMaxInt16));
        out.frames[i * 2 + 1] = static_cast<int16_t>(std::clamp(ir, -kMaxInt16, kMaxInt16));
    }
    return out;
}

} // namespace tftd
