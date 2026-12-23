// Drawbarz engine probe: runs the real plugin class with no host.   build/probe [--wav]
// Checks the tuning of the wheels, drawbar steps, foldback, the single-trigger percussion, key click, the scanner,
// the rotors' speeds, the valve's aliasing, the split with bass, every factory program (finite, bounded, audible,
// balanced, ends after release), a random-parameter stress run at three sample rates and block sizes from 1 to 512,
// and prints how fast it runs. Writes build/levels.txt for tools/bank.py --level.
#define GC_PLUGIN_ENTRY(X)
#include "../src/Drawbarz.cpp"
#include <chrono>
#include <cstdio>
#include <cstdlib>
using E = mpc::MidiEvent;
using Clock = std::chrono::steady_clock;

static void check(bool ok, const char* label) {
    if (!ok) { std::fprintf(stderr, "FAIL %s\n", label); std::exit(1); }
}
static Drawbarz* plugin;
static float L[512], R[512], *out[] = {L, R};
static double rate = 44100, spent = 0;
static long rendered = 0;
static std::vector<float> tape;
static bool record = false;

static void block(int n, std::initializer_list<E> events = {}) {
    mpc::ProcessContext c;
    c.outputs = out; c.numOutputs = 2; c.numFrames = n;
    c.midi = events.begin(); c.numMidiEvents = int(events.size());
    c.sampleRate = rate;
    auto start = Clock::now();
    plugin->process(c);
    spent += std::chrono::duration<double>(Clock::now() - start).count();
    rendered += n;
    for (int j = 0; j < n; j++) {
        check(std::isfinite(L[j]) && std::isfinite(R[j]), "finite");
        check(std::fabs(L[j]) <= 1.0f && std::fabs(R[j]) <= 1.0f, "bounded");
        if (record) { tape.push_back(L[j]); tape.push_back(R[j]); }
    }
}
static void run(double seconds) { for (int s = 0; s < int(seconds * rate); s += 128) block(128); }
static void fresh(int program) {
    delete plugin;
    plugin = new Drawbarz();
    plugin->prepare(rate, 512);
    plugin->setProgram(program);
    plugin->reset();
}
static void setp(int id, float v) { plugin->set(id, v); }
static void wav(const char* path) {
    FILE* f = std::fopen(path, "wb");
    check(f, "wav file");
    uint32_t bytes = uint32_t(tape.size() * 2), sr = uint32_t(rate);
    auto u32 = [&](uint32_t v) { std::fwrite(&v, 4, 1, f); };
    auto u16 = [&](uint16_t v) { std::fwrite(&v, 2, 1, f); };
    std::fwrite("RIFF", 4, 1, f); u32(36 + bytes); std::fwrite("WAVEfmt ", 8, 1, f); u32(16); u16(1); u16(2);
    u32(sr); u32(sr * 4); u16(4); u16(16); std::fwrite("data", 4, 1, f); u32(bytes);
    for (float s : tape) { int16_t v = int16_t(std::lround(clampf(s, -1, 1) * 32767)); std::fwrite(&v, 2, 1, f); }
    std::fclose(f);
}
static int programCalled(const char* name) {
    for (int i = 0; i < plugin->numPrograms(); i++)
        if (!std::strcmp(plugin->programName(i), name)) return i;
    check(false, name);
    return 0;
}
// One drawbar and nothing else: no click, leakage, vibrato, drive, cabinet or room.
static void bare(const char* reg = "008000000") {
    fresh(programCalled("Single Eight"));
    for (int j = 0; j < 9; j++) setp(ku1 + j, float(reg[j] - '0'));
    setp(kclick, 0); setp(kleak, 0); setp(khum, 0); setp(krotary, 0); setp(krmix, 0); setp(kdrive, 0); setp(kvolume, -6);
    setp(kwheeltone, 0);
}
static std::vector<double> capture(int N, const float* ch = L) {
    std::vector<double> x(N);
    for (int s = 0; s < N; s += 128) { block(128); for (int i = 0; i < 128; i++) x[s + i] = ch[i]; }
    return x;
}
static double power(const std::vector<double>& x, double hz) {       // Blackman-Harris window, one DFT bin
    const double pi = 3.14159265358979323846;
    int N = int(x.size());
    double re = 0, im = 0, w = 2 * pi * hz / rate;
    for (int i = 0; i < N; i++) {
        double a = 2 * pi * i / N, v = x[i] * (0.35875 - 0.48829 * std::cos(a) + 0.14128 * std::cos(2 * a) - 0.01168 * std::cos(3 * a));
        re += v * std::cos(w * i); im -= v * std::sin(w * i);
    }
    return re * re + im * im;
}
static double dB(double p) { return 10 * std::log10(p + 1e-30); }
static double crossingsHz(const std::vector<double>& x) {
    double first = -1, last = -1; int n = 0;
    for (size_t i = 1; i < x.size(); i++)
        if (x[i - 1] <= 0 && x[i] > 0) {
            double t = double(i - 1) + (0 - x[i - 1]) / (x[i] - x[i - 1]);
            if (first < 0) first = t; else { last = t; n++; }
        }
    return n ? n * rate / (last - first) : 0;
}
static double rms(const std::vector<double>& x, int a, int b) { double s = 0; for (int i = a; i < b; i++) s += x[i] * x[i]; return std::sqrt(s / std::max(1, b - a)); }

static void tuning() {
    // the gear ratios: A is exact, the others within a cent or so of equal temperament, as on the real generator
    double worst = 0;
    for (int w = 0; w < NW; w++) {
        double et = 440.0 * std::pow(2.0, (w + 24 - 69) / 12.0), cents = 1200 * std::log2(wheelHz(w) / et);
        worst = std::max(worst, std::fabs(cents));
    }
    std::printf("tuning: 91 wheels, the furthest %.2f cents from equal temperament\n", worst);
    check(worst < 2.5, "the gears are in tune");   // the top seven wheels (192 teeth on the F..B gears) are 1-2 cents sharp, as built
    for (int note : {69, 48, 96}) {
        bare();
        block(128, {E::noteOn(0, note, 100)});
        run(0.3);
        double hz = crossingsHz(capture(32768)), want = wheelHz(note - 24);
        std::printf("tuning: note %d plays %.3f Hz (wheel %.3f)\n", note, hz, want);
        check(std::fabs(hz - want) < 0.02 * want / 100, "a key plays its wheel");
    }
    bare(); setp(ktune, 50);
    block(128, {E::noteOn(0, 69, 100)}); run(0.3);
    double hz = crossingsHz(capture(32768));
    std::printf("tuning: Fine Tune +50 ct: A plays %.2f Hz\n", hz);
    check(std::fabs(1200 * std::log2(hz / 440) - 50) < 1, "fine tune");
}

static void drawbars() {
    double base = 0;
    for (int d : {8, 4, 1}) {
        bare(); setp(ku3, float(d));
        block(128, {E::noteOn(0, 60, 100)}); run(0.3);
        double p = dB(power(capture(16384), wheelHz(36)));
        if (d == 8) base = p;
        std::printf("drawbar: 8' at %d = %.1f dB\n", d, p - base);
        check(std::fabs((p - base) + 3.0 * (8 - d)) < 0.4, "3 dB a step");
    }
    bare("888888888"); setp(kperc, 0);
    block(128, {E::noteOn(0, 48, 100)}); run(0.3);
    auto x = capture(32768);
    static const int off[9] = {-12, 7, 0, 12, 19, 24, 28, 31, 36};
    for (int c = 0; c < 9; c++) check(dB(power(x, wheelHz(24 + off[c]))) > dB(power(x, wheelHz(24))) - 12, "all nine footages sound");
    // foldback: the top C's 1' has no wheel of its own and takes one two octaves down; the bottom C's 16' folds up
    bare("000000008"); setp(kperc, 0);
    block(128, {E::noteOn(0, 96, 100)}); run(0.3);
    x = capture(16384);
    std::printf("foldback: top C, 1': %.1f dB at %.0f Hz\n", dB(power(x, wheelHz(84))), wheelHz(84));
    check(crossingsHz(x) > 0.98 * wheelHz(84) && crossingsHz(x) < 1.02 * wheelHz(84), "high foldback");
    bare("800000000");
    block(128, {E::noteOn(0, 36, 100)}); run(0.3);
    double hz = crossingsHz(capture(32768));
    check(std::fabs(hz - wheelHz(12)) < 0.3, "low foldback");
}

static void percussion() {
    fresh(programCalled("Just The Ping"));
    setp(krotary, 0); setp(krmix, 0); setp(kpercdec, 1); setp(kclick, 0);
    block(128, {E::noteOn(0, 60, 100)});
    auto x = capture(44160);
    double early = rms(x, 400, 2400), late = rms(x, 30000, 34000);
    std::printf("percussion: %.1f dB after 0.7 s (fast)\n", 20 * std::log10(late / early));
    check(late < 0.02 * early, "percussion dies away");
    check(std::fabs(crossingsHz(std::vector<double>(x.begin() + 400, x.begin() + 4400)) - wheelHz(36 + 12)) < 3, "second harmonic");
    // a second key while the first is held does not strike again; after all keys are up it does
    block(128, {E::noteOn(0, 64, 100)});
    x = capture(8192);
    check(rms(x, 400, 2400) < 0.05 * early, "legato: no new strike");
    block(128, {E::noteOff(0, 60), E::noteOff(0, 64)}); run(0.2);
    block(128, {E::noteOn(0, 67, 100)});
    x = capture(8192);
    check(rms(x, 400, 2400) > 0.5 * early, "strikes again after all keys are up");
}

static void click() {
    double hf[2];
    for (int k = 0; k < 2; k++) {
        double sum = 0;
        for (int trial = 0; trial < 12; trial++) {      // the click depends on where the wheel is: take a few
            bare(); setp(kclick, k ? 100.0f : 0.0f);
            run(0.013 * trial + 0.05);
            block(128, {E::noteOn(0, 48, 127)});
            std::vector<double> x(L, L + 128);
            auto more = capture(896);
            x.insert(x.end(), more.begin(), more.end());
            for (int i = 2; i < 400; i++) { double d2 = x[i] - 2 * x[i - 1] + x[i - 2]; sum += d2 * d2; }   // the second difference: highs only
        }
        hf[k] = dB(sum);
    }
    std::printf("click: highs at the key's start, Key Click 0: %.1f dB, 100: %.1f dB\n", hf[0], hf[1]);
    check(hf[1] > hf[0] + 12, "Key Click makes the click");
}

static void scanner() {
    auto wobble = [](int type, bool on) {
        bare(); setp(kvib, float(type)); setp(kvibup, on ? 1.0f : 0.0f);
        block(128, {E::noteOn(0, 72, 100)}); run(0.5);
        auto x = capture(32768);
        double lo = 1e9, hi = 0, prev = -1;
        std::vector<double> t;
        for (size_t i = 1; i < x.size(); i++) if (x[i - 1] <= 0 && x[i] > 0) t.push_back(double(i - 1) - x[i - 1] / (x[i] - x[i - 1]));
        for (size_t i = 8; i < t.size(); i += 8) { double hz = 8 * rate / (t[i] - t[i - 8]); lo = std::min(lo, hz); hi = std::max(hi, hz); (void)prev; }
        return 1200 * std::log2(hi / lo) * 0.5;
    };
    double off = wobble(4, false), v1 = wobble(0, true), v3 = wobble(4, true);
    std::printf("scanner: off +-%.1f ct, V-1 +-%.1f ct, V-3 +-%.1f ct\n", off, v1, v3);
    check(off < 0.5 && v1 > 3 && v3 > 2.2 * v1 && v3 < 60, "the scanner bends the pitch, V-3 most");
}

static void rotors() {
    fresh(0);
    run(4);
    Organ& o = plugin->engine();
    std::printf("rotors: slow, horn %.2f Hz, drum %.2f Hz\n", o.cab.hornRotor.hz, o.cab.drumRotor.hz);
    check(std::fabs(o.cab.hornRotor.hz - 0.8) < 0.02, "horn slow");
    setp(kspeed, 2);
    run(1.0);
    double hornAt1 = o.cab.hornRotor.hz, drumAt1 = o.cab.drumRotor.hz;
    run(8);
    std::printf("rotors: fast, after 1 s horn %.2f drum %.2f, after 9 s horn %.2f drum %.2f Hz\n", hornAt1, drumAt1, o.cab.hornRotor.hz, o.cab.drumRotor.hz);
    check(hornAt1 > 5.5 && drumAt1 < 4.0 && std::fabs(o.cab.hornRotor.hz - 6.7) < 0.05 && std::fabs(o.cab.drumRotor.hz - 5.76) < 0.1, "the horn is up first, the drum follows");
    setp(kspeed, 1); run(8);
    check(o.cab.hornRotor.hz == 0 && o.cab.drumRotor.hz < 0.02, "brake stops them");
    // the mod wheel and the pedal change speed too, until the knob is moved
    block(128, {E::cc(0, 1, 127)}); run(3);
    check(o.cab.hornRotor.hz > 6, "mod wheel up = fast");
    block(128, {E::cc(0, 64, 127)}); block(128, {E::cc(0, 64, 0)}); run(4);
    check(o.cab.hornRotor.hz < 1.2, "pedal toggles to slow");
    // the spinning horn makes the two microphones differ and move
    fresh(0); setp(krmix, 0);
    block(128, {E::noteOn(0, 84, 100)}); run(0.5);
    double lo = 1e9, hi = 0;
    for (int k = 0; k < 30; k++) { auto x = capture(2048); double r = rms(x, 0, 2048); lo = std::min(lo, r); hi = std::max(hi, r); }
    std::printf("rotors: the left microphone's level moves %.1f dB as the horn turns\n", 20 * std::log10(hi / lo));
    check(hi > 1.3 * lo, "the horn's turning is heard");
}

static void valve() {
    // 6 kHz driven hard: its 5th and 7th overtones would fold back to 14.1 and 2.1 kHz at 44.1 kHz
    Valve v;
    std::vector<double> x(16384);
    for (int i = 0; i < 2000; i++) v.run(std::sin(2 * kPiD * 6000 * i / 44100.0), 12, 1, 0.18f);
    for (size_t i = 0; i < x.size(); i++) x[i] = v.run(float(std::sin(2 * kPiD * 6000 * (i + 2000) / 44100.0)), 12, 1, 0.18f);
    double save = rate; rate = 44100;
    double f = dB(power(x, 6000)), a1 = dB(power(x, 2100)), a2 = dB(power(x, 14100)), h3 = dB(power(x, 18000));
    rate = save;
    std::printf("valve: 6 kHz driven hard: 3rd overtone %.1f dB, folded 7th %.1f dB, folded 5th %.1f dB\n", h3 - f, a1 - f, a2 - f);
    check(a1 - f < -55 && a2 - f < -45, "the valve's overtones do not fold back");
    // and with Drive at 0 the organ is clean: nothing between the wheels
    bare();
    block(128, {E::noteOn(0, 60, 100)}); run(0.3);
    auto y = capture(16384);
    double third = dB(power(y, 3 * wheelHz(36))) - dB(power(y, wheelHz(36)));
    std::printf("valve: Drive 0, third overtone of a single wheel %.1f dB\n", third);
    check(third < -70, "clean when Drive is 0");
}

static void split() {
    bare("000000000");
    setp(kmanuals, 2); setp(ksplitpt, 60); setp(kp1, 8); setp(kp2, 0); setp(kperc, 0);
    for (int j = 0; j < 9; j++) setp(kl1 + j, 0);
    block(128, {E::noteOn(0, 40, 100)}); run(0.4);
    auto x = capture(32768);
    double hz = crossingsHz(x);
    std::printf("split + bass: E below the split plays the 16' pedal at %.2f Hz (%.2f)\n", hz, wheelHz(4));
    check(std::fabs(hz - wheelHz(4)) < 0.2, "the left hand's lowest key plays the pedals");
    block(128, {E::noteOn(0, 72, 100)}); run(0.2);
    check(std::fabs(crossingsHz(capture(16384)) - wheelHz(4)) < 0.3, "above the split is the upper manual (all its drawbars are in)");
    block(128, {E::noteOff(0, 40)}); run(3);
    check(rms(capture(4096), 0, 4096) < 1e-4, "silent after the bass key is up");
}

static void bank(bool save) {
    FILE* lv = std::fopen("build/levels.txt", "w");
    check(lv, "build/levels.txt");
    int count = plugin->numPrograms();
    for (int pr = 0; pr < count; pr++) {
        fresh(pr);
        run(2.2);                                            // the two seconds after a load
        record = save; tape.clear();
        block(128, {E::noteOn(0, 43, 100), E::noteOn(0, 60, 100), E::noteOn(0, 64, 96), E::noteOn(0, 67, 104), E::noteOn(0, 72, 110)});
        double sl = 0, sr2 = 0, peak = 0; long n = 0;
        for (int s = 0; s < int(3 * rate); s += 128) {
            block(128);
            for (int i = 0; i < 128; i++) { sl += L[i] * L[i]; sr2 += R[i] * R[i]; peak = std::max(peak, double(std::max(std::fabs(L[i]), std::fabs(R[i])))); n++; }
        }
        block(128, {E::noteOff(0, 43), E::noteOff(0, 60), E::noteOff(0, 64), E::noteOff(0, 67), E::noteOff(0, 72)});
        run(9);
        double tail = 0;
        for (int i = 0; i < 128; i++) tail = std::max(tail, double(std::fabs(L[i])));
        double l = dB(sl / n), r = dB(sr2 / n), both = dB((sl + sr2) / (2 * n));
        std::printf("program %2d %-18s %6.1f dB rms, peak %.2f, L-R %+.1f dB\n", pr, plugin->programName(pr), both, peak, l - r);
        std::fprintf(lv, "LEVEL\t%s\t%.2f\t%.4f\n", plugin->programName(pr), both, peak);
        check(both > -45, "a program is audible");
        check(std::fabs(l - r) < 5, "a program is balanced");     // a slow horn leans a short note to one microphone
        check(tail < 1e-4, "a program ends after its keys are up");
        if (save) { char path[160]; std::snprintf(path, sizeof path, "build/demo/%02d %s.wav", pr, plugin->programName(pr)); wav(path); record = false; }
    }
    std::fclose(lv);
}

static void stress() {
    Rng rng;
    for (double sr : {44100.0, 48000.0, 96000.0}) {
        rate = sr;
        fresh(0);
        int held[8] = {0};
        for (int b = 0; b < 2500; b++) {
            if (rng.uni() < 0.3f)
                for (int k = 0; k < 6; k++) {
                    int j = int(rng.uni() * kSound);
                    const auto& d = plugin->param(j);
                    setp(j, d.min + (d.max - d.min) * rng.uni());
                }
            if (rng.uni() < 0.02f) plugin->setProgram(int(rng.uni() * plugin->numPrograms()));
            int slot = int(rng.uni() * 8), n = 1 + int(rng.uni() * rng.uni() * 511);
            E ev[3]; int ne = 0;
            if (rng.uni() < 0.4f) {
                if (held[slot]) { ev[ne++] = E::noteOff(slot % 3, held[slot], 0); held[slot] = 0; }
                else { held[slot] = 20 + int(rng.uni() * 90); ev[ne++] = E::noteOn(slot % 3, held[slot], 1 + int(rng.uni() * 126), int(rng.uni() * n)); }
            }
            if (rng.uni() < 0.1f) ev[ne++] = E::cc(0, rng.uni() < 0.5f ? 1 : 64, int(rng.uni() * 127), n - 1);
            if (rng.uni() < 0.05f) { E e; e.size = 3; e.data[0] = 0xE0; e.data[1] = uint8_t(rng.uni() * 127); e.data[2] = uint8_t(rng.uni() * 127); e.sampleOffset = 0; ev[ne++] = e; }
            std::sort(ev, ev + ne, [](const E& a, const E& b2) { return a.sampleOffset < b2.sampleOffset; });
            mpc::ProcessContext c;
            c.outputs = out; c.numOutputs = 2; c.numFrames = n; c.midi = ev; c.numMidiEvents = ne; c.sampleRate = rate;
            plugin->process(c);
            for (int j = 0; j < n; j++) check(std::isfinite(L[j]) && std::isfinite(R[j]) && std::fabs(L[j]) <= 1 && std::fabs(R[j]) <= 1, "stress: finite and bounded");
        }
    }
    rate = 44100;
    std::printf("stress: random knobs, programs and notes at 44.1, 48 and 96 kHz, blocks of 1 to 512: fine\n");
}

static void speed() {
    fresh(programCalled("First Three Out"));
    run(1);
    block(128, {E::noteOn(0, 48, 100), E::noteOn(0, 55, 100), E::noteOn(0, 60, 100), E::noteOn(0, 64, 100), E::noteOn(0, 67, 100)});
    spent = 0; rendered = 0; run(10);
    std::printf("speed: First Three Out, five keys: %.2f %% of one core of this PC\n", 100 * spent / (rendered / rate));
    fresh(programCalled("Full Tilt")); setp(kcabdrive, 60); setp(kviblo, 1); setp(kmanuals, 2); setp(khum, 100);
    for (int j = 0; j < 9; j++) setp(kl1 + j, 8);
    run(1);
    block(128, {E::noteOn(0, 36, 100), E::noteOn(0, 43, 100), E::noteOn(0, 48, 100), E::noteOn(0, 52, 100), E::noteOn(0, 55, 100),
                E::noteOn(0, 60, 100), E::noteOn(0, 64, 100), E::noteOn(0, 67, 100), E::noteOn(0, 72, 100), E::noteOn(0, 76, 100)});
    spent = 0; rendered = 0; run(10);
    std::printf("speed: worst case (ten keys, every drawbar out on both manuals, both drives, all 91 wheels): %.2f %%\n", 100 * spent / (rendered / rate));
}

int main(int argc, char** argv) {
    bool save = argc > 1 && !std::strcmp(argv[1], "--wav");
    plugin = new Drawbarz();
    tuning(); drawbars(); percussion(); click(); scanner(); rotors(); valve(); split();
    bank(save); stress(); speed();
    std::printf("probe: all checks passed\n");
    return 0;
}
