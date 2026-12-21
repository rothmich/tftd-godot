"""Build the original base raid effects with NumPy and Godot 4.
Run with python tools/raid_audio.py path/to/godot_console.exe
"""
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
import numpy as np

RATE = 32000
rng = np.random.default_rng(2040)
project = Path(__file__).resolve().parents[1] / "project"
out = project / "interception" / "raid_audio"


def cue(name, length, peak, layers):
    """A layer is delay, gain, attack, decay and a noise band or resonant mode."""
    n = round(RATE * length)
    t = np.arange(n) / RATE
    dry = np.zeros(n)
    freq = np.fft.rfftfreq(n, 1 / RATE)
    for delay, gain, attack, decay, band in layers:
        u = np.maximum(0, t-delay)
        env = -np.expm1(-u/attack) * np.exp(-u/decay)
        if isinstance(band, list):
            low, high = band
            spectrum = np.fft.rfft(rng.normal(size=n))
            filt = (1-np.exp(-(freq/low)**4))*np.exp(-(freq/high)**2)
            x = np.fft.irfft(spectrum*filt, n)
            x /= x.std()
        else:
            # A damped resonator, with optional initial frequency offset and decay.
            hz, offset, tau = band
            x = np.sin(2*np.pi*(hz*u-offset*tau*np.expm1(-u/tau)))
        dry += x * env * gain
    if name in ("torpedo", "pwt", "collapse"):
        # Small resonant bubbles rise in pitch as they leave the pressure front.
        for _ in range(240):
            onset = rng.uniform(.06, .88) if name != "collapse" else rng.uniform(.61, 2.2)
            i = round(onset*RATE)
            u = t[:int(.05*RATE)]
            f = rng.uniform(420, 2150)
            tone = np.sin(2*np.pi*f*u*(1+2.2*u))
            dry[i:i+len(u)] += rng.uniform(.02,.155)*tone*np.exp(-u*f*.115)*(-np.expm1(-u*3400))
    dry = np.tanh(dry * .84)
    channels = []
    for side in (-1,1):
        # Early hull and seabed returns, then diffuse, high-frequency-damped reflections.
        impulse = np.zeros(n)
        for delay, gain in ((.043,.19), (.082,-.13), (.153,.095), (.231,.068)):
            impulse[int(RATE*(delay+side*.0017))] = gain
        impulse += .011*rng.normal(size=n)*np.exp(-t/.245)*(t>.052)
        response = np.fft.rfft(impulse,2*n)*np.exp(-(np.fft.rfftfreq(2*n,1/RATE)/1480)**2)
        tail = np.fft.irfft(np.fft.rfft(dry,2*n)*response)[:n]
        channels.append((dry+tail)*np.clip((length-t)/.12,0,1))
    samples = np.stack(channels,axis=1)
    with wave.open(str(tmp / (name+".wav")), "wb") as w:
        w.setparams((2,2,RATE,n,"NONE",""))
        w.writeframes((samples * (32700*peak/np.max(np.abs(samples)))).astype("<i2").tobytes())


def design():
    # Distant sonar return across the sound of an approaching drive.
    cue("contact", 2.55, .22, [
        (0,.45,.21,.82,[45,155]), (.05,.19,.31,.66,[170,500]),
        (.18,.45,.006,.29,(506,16,.023)), (.18,.14,.005,.116,(1022,0,1)),
        (.54,.12,.018,.31,(505,2,.1)), (.07,.22,.33,1.1,(66,8,.6))])
    cue("torpedo", 1.42, .38, [
        (0,.81,.001,.055,[180,2100]), (.005,.86,.003,.11,(69,117,.019)),
        (.063,.53,.016,.21,[110,600]), (.11,.33,.071,.26,[410,2400]),
        (.29,.22,.035,.19,[650,1400])])
    cue("gauss", 1.2, .39, [
        (0,.68,.0007,.027,[650,4300]), (.002,.94,.0009,.085,[140,1100]),
        (.01,.76,.001,.14,(85,82,.022)), (.014,.26,.002,.08,(386,-20,.043)),
        (.085,.51,.002,.052,[290,2100]), (.12,.18,.025,.22,[140,480])])
    cue("sonic", 1.38, .34, [
        (0,.65,.003,.142,(142,133,.046)), (0,.31,.002,.13,(282,263,.045)),
        (.008,.63,.002,.18,[175,990]), (.07,.34,.015,.19,[450,1780]),
        (.034,.28,.024,.25,(84,20,.08))])
    cue("pwt", 1.55, .4, [
        (0,.65,.002,.079,[70,750]), (.042,.64,.003,.1,[340,1880]),
        (.04,1.1,.003,.126,(58,152,.033)), (.132,.42,.017,.269,[92,370]),
        (.16,.28,.083,.23,[610,1800]), (.187,.23,.078,.21,(163,86,.11))])
    cue("lance", 1.25, .31, [
        (0,.27,.014,.12,[150,1700]), (.018,.55,.012,.17,(96,175,.076)),
        (.021,.32,.01,.16,(152,264,.069)), (.05,.15,.009,.186,[250,750]),
        (.012,.24,.009,.24,(62,32,.07))])
    cue("impact", 1.84, .36, [
        (0,.65,.001,.036,[420,2290]), (.004,.97,.003,.18,[60,290]),
        (.011,.85,.003,.2,(53,57,.035)), (.054,.38,.03,.245,[180,670]),
        (.18,.42,.007,.124,[70,400]), (.21,.19,.033,.32,[310,990])])
    cue("breach", 1.89, .39, [
        (0,1.13,.001,.046,[480,2800]), (.006,1,.002,.17,[105,660]),
        (.01,1.15,.001,.204,(62,88,.025)), (.035,.33,.007,.146,(211,-16,.084)),
        (.096,.62,.003,.08,[490,1480]), (.143,.47,.018,.29,[60,280]),
        (.31,.29,.016,.18,[210,1330])])
    cue("shield", 1.91, .34, [
        (0,.48,.14,.38,[73,209]), (.02,.29,.13,.46,(110,-11,.22)),
        (.07,.17,.12,.45,(166,-14,.31)), (.08,.14,.15,.38,(222,-19,.28)),
        (.26,.44,.083,.22,[390,1400]), (.42,.52,.012,.24,[60,330]),
        (.43,.47,.03,.32,(54,20,.066))])
    cue("collapse", 2.85, .58, [
        (0,.34,.03,.38,(119,22,.19)), (.07,.42,.04,.33,[172,432]),
        (.28,.55,.007,.096,[340,1370]), (.38,1.14,.002,.42,[52,215]),
        (.394,1.12,.005,.396,(49,65,.044)), (.44,.54,.01,.18,[180,1100]),
        (.74,.69,.002,.19,[156,790]), (.79,.64,.03,.37,[55,160]),
        (.95,.33,.12,.38,[250,1230]), (1.18,.25,.071,.32,(64,24,.22))])


if __name__ == "__main__":
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        design()
        pack = tmp / "pack.gd"
        pack.write_text("""extends SceneTree
func _initialize():
    for path in OS.get_cmdline_user_args():
        var stream := AudioStreamWAV.load_from_file(path)
        var dest := "res://interception/raid_audio/" + path.get_file().get_basename() + ".res"
        if not stream or ResourceSaver.save(stream, dest) != OK:
            quit(1)
            return
    quit()
""", encoding="utf8")
        subprocess.run([sys.argv[1],"--headless","--path",str(project),"--script",str(pack),"--",
                        *[p.as_posix() for p in sorted(tmp.glob("*.wav"))]],check=True)
