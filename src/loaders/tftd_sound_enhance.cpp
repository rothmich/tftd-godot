#include "loaders/tftd_sound_enhance.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstring>

namespace tftd {

namespace {

constexpr float PI_F = 3.14159265358979323846f;
constexpr float TWO_PI_F = 6.28318530717958647692f;

inline uint32_t read_u32_be(const uint8_t *p) {
    return (static_cast<uint32_t>(p[0]) << 24) |
           (static_cast<uint32_t>(p[1]) << 16) |
           (static_cast<uint32_t>(p[2]) << 8)  |
           static_cast<uint32_t>(p[3]);
}

struct XorShift32 {
    uint32_t state;
    explicit XorShift32(uint32_t seed) : state(seed ? seed : 0x9E3779B9u) {}
    uint32_t next_u32() {
        uint32_t x = state;
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        state = x;
        return x;
    }
    // Uniform float in [0, 1)
    float next_f01() {
        return static_cast<float>(next_u32() >> 8) * (1.0f / 16777216.0f);
    }
    // Uniform float in [-1, 1)
    float next_sym() {
        return next_f01() * 2.0f - 1.0f;
    }
};

template <size_t N> static const std::vector<std::complex<float>> &twiddles() {
    static const std::vector<std::complex<float>> table = [] {
        std::vector<std::complex<float>> w(N / 2);
        for (size_t k = 0; k < N / 2; ++k) w[k] = std::polar(1.0f, -TWO_PI_F * static_cast<float>(k) / static_cast<float>(N));
        return w;
    }();
    return table;
}

// In-place iterative radix-2 Cooley-Tukey FFT of 512 or 1024 points.
static void fft_radix2(std::vector<std::complex<float>> &a, bool inverse) {
    const size_t n = a.size();
    for (size_t i = 1, j = 0; i < n; ++i) {
        size_t bit = n >> 1;
        for (; j & bit; bit >>= 1) j ^= bit;
        j ^= bit;
        if (i < j) std::swap(a[i], a[j]);
    }

    // Multiplied out by hand: std::complex checks every product for NaN, which takes most of the time.
    const std::complex<float> *turn = (n == 512 ? twiddles<512>() : twiddles<1024>()).data();
    const float sign = inverse ? -1.0f : 1.0f;
    for (size_t half = 1, stride = n / 2; half < n; half <<= 1, stride >>= 1) {
        for (size_t i = 0; i < n; i += 2 * half) {
            for (size_t j = 0; j < half; ++j) {
                const float wr = turn[j * stride].real(), wi = sign * turn[j * stride].imag();
                const std::complex<float> b = a[i + j + half], u = a[i + j];
                const std::complex<float> v(b.real() * wr - b.imag() * wi, b.real() * wi + b.imag() * wr);
                a[i + j] = u + v;
                a[i + j + half] = u - v;
            }
        }
    }

    if (inverse) {
        const float inv_n = 1.0f / static_cast<float>(n);
        for (auto &x : a) x *= inv_n;
    }
}

static float bessel_i0(float x) {
    float sum = 1.0f;
    float term = 1.0f;
    const float y = (x * x) * 0.25f;
    for (int k = 1; k <= 20; ++k) {
        term *= y / static_cast<float>(k * k);
        sum += term;
        if (term < 1e-8f * sum) break;
    }
    return sum;
}

// Precomputed 4x32 Kaiser windowed-sinc polyphase upsampler (cutoff 5200 Hz at 44100 Hz, beta 8.2 -> < -82 dB stopband)
struct Polyphase4x {
    static constexpr int PHASES = 4;
    static constexpr int TAPS = 32;
    std::array<std::array<float, TAPS>, PHASES> h{};
};

static const Polyphase4x &get_polyphase_4x() {
    static const Polyphase4x tbl = []() {
        constexpr int PHASES = Polyphase4x::PHASES, TAPS = Polyphase4x::TAPS;
        Polyphase4x p{};
        constexpr float HALF = 0.5f * static_cast<float>(PHASES * TAPS);
        constexpr float FC = 5200.0f / 44100.0f; // normalized cutoff
        constexpr float BETA = 8.2f;
        const float inv_i0 = 1.0f / bessel_i0(BETA);
        for (int ph = 0; ph < PHASES; ++ph) {
            float sum = 0.0f;
            for (int t = 0; t < TAPS; ++t) {
                // Distance from output sample 4i + ph to input sample i + t - TAPS / 2 + 1.
                const float x = static_cast<float>(PHASES * (t - TAPS / 2 + 1) - ph);
                const float sinc = (std::abs(x) < 1e-6f) ? (2.0f * FC) : (std::sin(TWO_PI_F * FC * x) / (PI_F * x));
                const float r = x / HALF;
                p.h[ph][t] = sinc * bessel_i0(BETA * std::sqrt(std::max(0.0f, 1.0f - r * r))) * inv_i0;
                sum += p.h[ph][t];
            }
            for (float &v : p.h[ph]) v /= sum; // unity gain
        }
        return p;
    }();
    return tbl;
}

static float loud_rms(const std::vector<float> &x) {
    float peak = 0.0f;
    for (float v : x) peak = std::max(peak, std::abs(v));
    if (peak < 1e-6f) return 0.0f;
    const float thresh = peak * 0.25f;
    double sum = 0.0;
    size_t cnt = 0;
    for (float v : x) {
        if (std::abs(v) >= thresh) {
            sum += static_cast<double>(v) * v;
            ++cnt;
        }
    }
    return (cnt > 0) ? static_cast<float>(std::sqrt(sum / static_cast<double>(cnt))) : 0.0f;
}

// Stage (b): Cubic Hermite de-clipping for runs of >= 2 clipped samples, clamped to +-1.6
static void declip_cubic(std::vector<float> &x, const std::vector<uint8_t> &clipped) {
    const size_t n = x.size();
    size_t i = 0;
    while (i < n) {
        if (!clipped[i]) {
            ++i;
            continue;
        }
        size_t j = i;
        while (j + 1 < n && clipped[j + 1]) ++j;
        const size_t run_len = j - i + 1;
        if (run_len >= 2 && i > 0 && j + 1 < n) {
            const size_t i0 = i - 1;
            const size_t i1 = j + 1;
            const float y0 = x[i0];
            const float y1 = x[i1];
            const float span = static_cast<float>(i1 - i0);
            const float m0 = ((i0 > 0) ? (y0 - x[i0 - 1]) : 0.0f) * span;
            const float m1 = ((i1 + 1 < n) ? (x[i1 + 1] - y1) : 0.0f) * span;

            for (size_t k = i; k <= j; ++k) {
                const float t = static_cast<float>(k - i0) / span;
                const float t2 = t * t;
                const float t3 = t2 * t;
                const float h00 =  2.0f * t3 - 3.0f * t2 + 1.0f;
                const float h10 =         t3 - 2.0f * t2 + t;
                const float h01 = -2.0f * t3 + 3.0f * t2;
                const float h11 =         t3 -        t2;
                const float val = h00 * y0 + h10 * m0 + h01 * y1 + h11 * m1;
                x[k] = std::clamp(val, -1.6f, 1.6f);
            }
        }
        i = j + 1;
    }
}

// Stage (c): STFT spectral subtraction at 11025 Hz (N=512, 75% overlap, sqrt-Hann)
// Also returns fraction of energy under 300 Hz for Stage (f).
static float spectral_denoise_11k(std::vector<float> &x) {
    constexpr int N = 512;
    constexpr int HOP = 128;
    constexpr int BINS = N / 2 + 1;
    const size_t len = x.size();
    if (len < 16) return 0.0f;

    std::array<float, N> win{};
    float win_e = 0.0f;
    for (int i = 0; i < N; ++i) {
        const float h = 0.5f * (1.0f - std::cos(TWO_PI_F * static_cast<float>(i) / static_cast<float>(N)));
        win[i] = std::sqrt(h);
        win_e += h;
    }

    const size_t n_frames = (len + HOP - 1) / HOP + 1;
    std::vector<std::vector<std::complex<float>>> spec(n_frames, std::vector<std::complex<float>>(N));
    std::vector<float> frame_energy(n_frames, 0.0f);

    double low_e = 0.0;
    double tot_e = 0.0;

    for (size_t f = 0; f < n_frames; ++f) {
        const int start = static_cast<int>(f) * HOP - N / 2;
        auto &buf = spec[f];
        for (int i = 0; i < N; ++i) {
            const int idx = start + i;
            const float s = (idx >= 0 && idx < static_cast<int>(len)) ? x[idx] : 0.0f;
            buf[i] = std::complex<float>(s * win[i], 0.0f);
        }
        fft_radix2(buf, false);

        float fe = 0.0f;
        for (int k = 0; k < BINS; ++k) {
            const float p2 = std::norm(buf[k]);
            fe += p2;
            if (k >= 1 && k <= 14) low_e += p2; // ~21.5..301 Hz
            if (k >= 1) tot_e += p2;
        }
        frame_energy[f] = fe;
    }

    // 10th percentile noise floor per bin, capped to 8-bit quantization+dither (~1.5 steps RMS)
    const float max_q_var = (1.5f / 128.0f) * (1.5f / 128.0f);
    const float max_bin_noise = max_q_var * win_e; // Parseval white-noise power per FFT bin

    std::array<float, BINS> noise_floor{};
    std::vector<float> col(n_frames);
    const size_t p10_idx = std::min(n_frames - 1, n_frames / 10);

    for (int k = 0; k < BINS; ++k) {
        for (size_t f = 0; f < n_frames; ++f) col[f] = std::norm(spec[f][k]);
        std::nth_element(col.begin(), col.begin() + p10_idx, col.end());
        noise_floor[k] = 1.5f * std::min(9.0f * col[p10_idx], max_bin_noise); // the 10th percentile is about a ninth of the mean
    }

    // Wiener gain with floor 0.12, frequency & time smoothing, and >6 dB attack bypass
    std::array<float, BINS> prev_gain;
    prev_gain.fill(1.0f);
    std::array<float, BINS> cur_gain{};
    std::array<float, BINS> sm_gain{};

    std::vector<float> out(len, 0.0f);
    std::vector<float> wsum(len, 0.0f);

    for (size_t f = 0; f < n_frames; ++f) {
        const bool is_attack = (f == 0) || (frame_energy[f] > 4.0f * std::max(frame_energy[f - 1], 1e-12f));
        if (is_attack) {
            cur_gain.fill(1.0f);
        } else {
            for (int k = 0; k < BINS; ++k) {
                const float p2 = std::norm(spec[f][k]);
                const float g = (p2 > 1e-12f) ? std::max(0.12f, 1.0f - noise_floor[k] / p2) : 0.12f;
                cur_gain[k] = g;
            }
            // Frequency smoothing (3-tap)
            for (int k = 0; k < BINS; ++k) {
                const float gl = (k > 0) ? cur_gain[k - 1] : cur_gain[k];
                const float gr = (k + 1 < BINS) ? cur_gain[k + 1] : cur_gain[k];
                sm_gain[k] = 0.25f * gl + 0.50f * cur_gain[k] + 0.25f * gr;
            }
            // Time smoothing
            for (int k = 0; k < BINS; ++k) {
                cur_gain[k] = 0.65f * prev_gain[k] + 0.35f * sm_gain[k];
            }
        }
        prev_gain = cur_gain;

        auto &buf = spec[f];
        buf[0] *= cur_gain[0];
        buf[N / 2] *= cur_gain[N / 2];
        for (int k = 1; k < N / 2; ++k) {
            buf[k] *= cur_gain[k];
            buf[N - k] = std::conj(buf[k]);
        }

        fft_radix2(buf, true);
        const int start = static_cast<int>(f) * HOP - N / 2;
        for (int i = 0; i < N; ++i) {
            const int idx = start + i;
            if (idx >= 0 && idx < static_cast<int>(len)) {
                out[idx] += buf[i].real() * win[i];
                wsum[idx] += win[i] * win[i];
            }
        }
    }

    for (size_t i = 0; i < len; ++i) {
        x[i] = (wsum[i] > 1e-6f) ? (out[i] / wsum[i]) : 0.0f;
    }
    return (tot_e > 1e-12) ? static_cast<float>(low_e / tot_e) : 0.0f;
}

// Stage (d): 4x polyphase Kaiser windowed-sinc upsampling (11025 -> 44100 Hz)
static std::vector<float> upsample_4x(const std::vector<float> &in) {
    const auto &poly = get_polyphase_4x();
    const int n_in = static_cast<int>(in.size());
    std::vector<float> out(static_cast<size_t>(n_in) * 4, 0.0f);
    constexpr int HALF_TAPS = Polyphase4x::TAPS / 2;

    for (int i = 0; i < n_in; ++i) {
        for (int ph = 0; ph < 4; ++ph) {
            float acc = 0.0f;
            const auto &taps = poly.h[ph];
            for (int t = 0; t < Polyphase4x::TAPS; ++t) {
                const int idx = i + t - HALF_TAPS + 1;
                if (idx >= 0 && idx < n_in) {
                    acc += in[idx] * taps[t];
                }
            }
            out[static_cast<size_t>(i) * 4 + ph] = acc;
        }
    }
    return out;
}

// Stage (e): Bandwidth extension at 44100 Hz (2.6..5.2 kHz -> 5.2..10.4 kHz -> 10.4..16 kHz)
static void extend_bandwidth_44k(std::vector<float> &x, XorShift32 &rng) {
    constexpr int N = 1024;
    constexpr int HOP = 256;
    static_assert(HOP * 4 == N);
    // Bin indices at 44100 Hz / 1024 (43.066 Hz/bin)
    constexpr int B_2K   = 46;
    constexpr int B_2K6  = 60;
    constexpr int B_5K2  = 121;
    constexpr int B_10K4 = 242;
    constexpr int B_16K  = 372;

    const size_t len = x.size();
    if (len < 32) return;

    std::array<float, N> win{};
    for (int i = 0; i < N; ++i) {
        win[i] = std::sqrt(0.5f * (1.0f - std::cos(TWO_PI_F * static_cast<float>(i) / static_cast<float>(N))));
    }

    const size_t n_frames = (len + HOP - 1) / HOP + 1;
    std::vector<float> out(len, 0.0f);
    std::vector<float> wsum(len, 0.0f);
    std::vector<std::complex<float>> buf(N);

    for (size_t f = 0; f < n_frames; ++f) {
        const int start = static_cast<int>(f) * HOP - N / 2;
        for (int i = 0; i < N; ++i) {
            const int idx = start + i;
            const float s = (idx >= 0 && idx < static_cast<int>(len)) ? x[idx] : 0.0f;
            buf[i] = std::complex<float>(s * win[i], 0.0f);
        }
        fft_radix2(buf, false);

        // Measure 2.6..5.2 kHz energy and spectral slope between 2..3.5 kHz and 3.5..5.2 kHz
        float e_lo = 0.0f, e_hi = 0.0f, e_src = 0.0f;
        for (int k = B_2K; k < 81; ++k) e_lo += std::norm(buf[k]);
        for (int k = 81; k < B_5K2; ++k) e_hi += std::norm(buf[k]);
        for (int k = B_2K6; k < B_5K2; ++k) e_src += std::norm(buf[k]);

        const float src_rms = std::sqrt(e_src / static_cast<float>(B_5K2 - B_2K6));
        if (src_rms > 1e-4f) {
            // Slope per octave: at least 6 dB/oct falling (<= 0.5 amplitude/oct), capped at -12 dB (0.25x)
            const float ratio = (e_lo > 1e-12f) ? std::sqrt(e_hi / e_lo) : 0.25f;
            const float oct1_gain = std::clamp(ratio * 0.5f, 0.04f, 0.25f);
            const float oct2_gain = oct1_gain * std::min(0.5f, oct1_gain * 1.5f);

            auto fill_band = [&](int k_start, int k_end, float gain) {
                const int src_span = B_5K2 - B_2K6;
                for (int k = k_start; k < k_end && k < N / 2; ++k) {
                    const int src_k = B_2K6 + ((k - k_start) % src_span);
                    // A shift by whole bins turns the phase by a quarter circle per bin and hop.
                    const int turns = static_cast<int>((static_cast<size_t>(k - src_k) * f) & 3u);
                    static constexpr std::complex<float> QUARTER[4] = {{1.0f, 0.0f}, {0.0f, 1.0f}, {-1.0f, 0.0f}, {0.0f, -1.0f}};
                    const std::complex<float> harm = buf[src_k] * QUARTER[turns] * (gain * 0.7f);
                    const float rand_ph = rng.next_sym() * PI_F;
                    const std::complex<float> nois = std::polar(src_rms * gain * 0.7f, rand_ph);
                    buf[k] += harm + nois;
                    buf[N - k] = std::conj(buf[k]);
                }
            };

            fill_band(B_5K2, B_10K4, oct1_gain);
            fill_band(B_10K4, B_16K, oct2_gain);
        }

        fft_radix2(buf, true);
        for (int i = 0; i < N; ++i) {
            const int idx = start + i;
            if (idx >= 0 && idx < static_cast<int>(len)) {
                out[idx] += buf[i].real() * win[i];
                wsum[idx] += win[i] * win[i];
            }
        }
    }

    for (size_t i = 0; i < len; ++i) {
        x[i] = (wsum[i] > 1e-6f) ? (out[i] / wsum[i]) : 0.0f;
    }
}

// Stage (f): +3 dB low-shelf biquad at 90 Hz (44100 Hz)
static void apply_low_shelf_90hz(std::vector<float> &x) {
    constexpr float A = 1.1885022f; // 10^(3 / 40)
    constexpr float W0 = TWO_PI_F * 90.0f / 44100.0f;
    const float cs = std::cos(W0);
    const float sn = std::sin(W0);
    const float alpha = sn * 0.70710678f;
    const float sqA2 = 2.0f * std::sqrt(A) * alpha;

    const float b0 =    A * ((A + 1.0f) - (A - 1.0f) * cs + sqA2);
    const float b1 = 2.0f * A * ((A - 1.0f) - (A + 1.0f) * cs);
    const float b2 =    A * ((A + 1.0f) - (A - 1.0f) * cs - sqA2);
    const float a0 =        (A + 1.0f) + (A - 1.0f) * cs + sqA2;
    const float a1 = -2.0f * ((A - 1.0f) + (A + 1.0f) * cs);
    const float a2 =        (A + 1.0f) + (A - 1.0f) * cs - sqA2;

    const float inv_a0 = 1.0f / a0;
    float x1 = 0.0f, x2 = 0.0f, y1 = 0.0f, y2 = 0.0f;
    for (float &s : x) {
        const float y = (b0 * s + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2) * inv_a0;
        x2 = x1; x1 = s;
        y2 = y1; y1 = y;
        s = y;
    }
}

// Soft limiter at -0.3 dBFS (0.966) with smooth knee above 0.85
inline float soft_limit(float s) {
    constexpr float KNEE = 0.85f;
    constexpr float CEIL = 0.966f;
    const float a = std::abs(s);
    if (a <= KNEE) return s;
    const float excess = (a - KNEE) / (CEIL - KNEE);
    const float y = KNEE + (CEIL - KNEE) * std::tanh(excess);
    return (s >= 0.0f) ? y : -y;
}

} // namespace

std::vector<uint8_t> strip_8svx_header(const std::vector<uint8_t> &pcm8) {
    if (pcm8.size() >= 12 &&
        std::memcmp(pcm8.data(), "FORM", 4) == 0 &&
        std::memcmp(pcm8.data() + 8, "8SVX", 4) == 0) {
        size_t pos = 12;
        while (pos + 8 <= pcm8.size()) {
            const uint32_t sz = read_u32_be(pcm8.data() + pos + 4);
            const size_t data_pos = pos + 8;
            if (std::memcmp(pcm8.data() + pos, "BODY", 4) == 0) {
                const size_t end = std::min(pcm8.size(), data_pos + static_cast<size_t>(sz));
                return std::vector<uint8_t>(pcm8.begin() + data_pos, pcm8.begin() + end);
            }
            pos = data_pos + static_cast<size_t>(sz) + (sz & 1u);
        }
    }
    return pcm8;
}

EnhancedSound enhance_sound(const std::vector<uint8_t> &pcm8, uint32_t seed) {
    EnhancedSound out;
    out.rate = 44100;

    // (a) Header strip, float conversion & DC removal
    const std::vector<uint8_t> body = strip_8svx_header(pcm8);
    if (body.empty()) return out;

    const size_t n11 = body.size();
    std::vector<float> x(n11);
    std::vector<uint8_t> clipped(n11, 0);
    double dc_sum = 0.0;

    for (size_t i = 0; i < n11; ++i) {
        const int8_t s8 = static_cast<int8_t>(body[i]);
        if (s8 == 127 || s8 == -128) clipped[i] = 1;
        x[i] = static_cast<float>(s8) * (1.0f / 128.0f);
        dc_sum += x[i];
    }
    const float dc = static_cast<float>(dc_sum / static_cast<double>(n11));
    for (float &v : x) v -= dc;

    const float orig_rms = loud_rms(x);

    // (b) Cubic Hermite de-clipping
    declip_cubic(x, clipped);

    // (c) Short-time spectral subtraction at 11025 Hz
    const float low_energy_ratio = spectral_denoise_11k(x);

    // (d) 4x Kaiser windowed-sinc polyphase upsampling to 44100 Hz
    std::vector<float> y = upsample_4x(x);

    // (e) Bandwidth extension (2.6..5.2 -> 5.2..10.4 -> 10.4..16 kHz)
    XorShift32 rng(seed);
    extend_bandwidth_44k(y, rng);

    // (f) Gentle +3 dB low shelf at 90 Hz for bass-heavy sounds (> 40% energy under 300 Hz)
    if (low_energy_ratio > 0.40f) {
        apply_low_shelf_90hz(y);
    }

    // (h-1) Loudness match to original loud-part RMS (before width & limiting)
    const float cur_rms = loud_rms(y);
    if (orig_rms > 1e-5f && cur_rms > 1e-5f) {
        const float gain = std::clamp(orig_rms / cur_rms, 0.5f, 2.0f);
        for (float &v : y) v *= gain;
    }

    const size_t n44 = y.size();

    // (h-2) Fade-in 1 ms (44 samples), fade-out 8 ms (353 samples), soft limit -0.3 dBFS, TPDF dither to 16-bit
    const size_t fade_in  = std::min(n44, static_cast<size_t>(44));
    const size_t fade_out = std::min(n44, static_cast<size_t>(353));

    out.samples.resize(n44);

    for (size_t i = 0; i < n44; ++i) {
        float env = 1.0f;
        if (i < fade_in) {
            env *= static_cast<float>(i) / static_cast<float>(fade_in);
        }
        if (i + fade_out >= n44) {
            env *= static_cast<float>(n44 - 1 - i) / static_cast<float>(fade_out);
        }

        const float dither = rng.next_f01() - rng.next_f01(); // TPDF
        out.samples[i] = static_cast<int16_t>(std::clamp(static_cast<int>(std::lround(soft_limit(y[i] * env) * 32767.0f + dither)), -32766, 32766));
    }

    return out;
}

} // namespace tftd
