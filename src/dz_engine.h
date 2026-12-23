// GreasyCratez Drawbarz: the organ itself. SPDX-License-Identifier: MIT
// Copyright (c) 2026 GreasyCratez
//
// Our own design, written from the published facts about electromechanical tonewheel organs (gear ratios, drawbar
// footages, foldback, single-trigger percussion, scanner vibrato, two-rotor speaker). No code from any other organ.
//
//   91 tonewheels turn all the time (Wheels: one rotating phasor each, four at a time)
//   a key closes nine contacts, each a little later than the last, onto its manual's busbars: every contact adds its
//   wheel at its drawbar's level to that manual's bus. A wheel is switched in wherever its wave happens to be:
//   that is the key click.
//   upper bus -> scanner vibrato --+
//   lower bus -> scanner vibrato --+--> swell pedal -> tone -> valve preamp (2x oversampled) --> cabinet --> reverb
//   pedal bus ---------------------+                                                             |
//   percussion bus x decaying envelope (struck once, until all keys are up) --+                  |
//   cabinet: 800 Hz crossover -> treble horn (two voices a mic: the horn mouth and its reflection, Doppler, loudness
//   and brightness follow the angle) + bass drum (turning the other way) -> two microphones
#pragma once
#include "mpc_plugin.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>

namespace dz {

constexpr int TICK = 16;             // samples between looks at the key contacts
constexpr int NW = 91, NG = 23;      // tonewheels, groups of four (the 92nd is silent)
constexpr int NKEY = 61, NPED = 25;
enum Bus { UP, LO, PD, PK, NBUS };   // upper, lower, pedals, percussion
constexpr float kPi = 3.14159265358979f;
constexpr double kPiD = 3.14159265358979323846;

inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
inline float sat(float x) { return clampf(x, 0.0f, 1.0f); }
inline float onePole(float hz, float sr) { return 1.0f - std::exp(-2.0f * kPi * std::min(hz, 0.45f * sr) / sr); }
inline float timeCoef(float seconds, float sr) { return 1.0f - std::exp(-1.0f / (std::max(seconds, 1e-5f) * sr)); }

struct Rng {
    uint32_t s = 0x2545F491u;
    uint32_t next() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
    float uni() { return (float)(next() >> 8) * (1.0f / 16777216.0f); }
};

typedef float v4 __attribute__((vector_size(16), aligned(16)));
inline v4 splat(float x) { return (v4){ x, x, x, x }; }

// What the knobs say, worked out once a block by the plugin.
struct Ctl {
    float sr = 44100.0f;
    int bars[3][9] = {};                         // drawbars 0..8: upper, lower, pedals (two)
    bool perc = true, percSoft = false, percFast = true, percThird = true;
    float percLevel = 1.0f;
    int vib = 5; bool vibUp = true, vibLo = false; float vibDepth = 1.0f;
    int speed = 0;                               // 0 slow, 1 brake, 2 fast
    float drive = 0.25f, swell = 1.0f, bassDb = 0.0f, trebleDb = 0.0f;
    float click = 0.45f, leak = 0.25f, wheelTone = 0.0f, hum = 0.05f, velo = 0.0f;
    int manuals = 0, splitPt = 60, upperOct = 0, lowerOct = 1, transpose = 0;
    float pedSus = 0.2f;
    float slowRate = 0.8f, fastRate = 6.7f, inertia = 1.0f;
    bool rotary = true, drumSlow = false, hornOn = true, drumOn = true;
    float balance = 0.0f, hornTone = 0.5f, micWidth = 0.75f, micDist = 0.35f, doppler = 1.0f, cabDrive = 0.0f;
    float rmix = 0.12f, rsize = 0.5f, rdamp = 0.45f;
    float tune = 0.0f, bendRange = 2.0f, width = 1.0f, volume = 0.4f;
    int wheelMode = 0, pedalMode = 0;
};

// ---- the generator ------------------------------------------------------------------------------------------------
// The real thing: a 20 rev/s motor, twelve gear pairs, wheels of 2 to 192 teeth. Wheel 0 is the lowest C (32.7 Hz).
inline double wheelHz(int w)
{
    static const double drive[12] = { 85, 71, 67, 105, 103, 84, 74, 98, 96, 88, 67, 108 };
    static const double driven[12] = { 104, 82, 73, 108, 100, 77, 64, 80, 74, 64, 46, 70 };
    if (w < 84) { const int n = w % 12; return 20.0 * drive[n] / driven[n] * (double)(2 << (w / 12)); }
    const int n = w - 84 + 5;                    // the top seven wheels have 192 teeth on the F..B gears
    return 20.0 * drive[n] / driven[n] * 192.0;
}

struct Wheels {
    v4 x[NG], y[NG], c[NG], s[NG], c16[NG], s16[NG], sa[NG], sb[NG];
    v4 amp[NBUS][NG], tgt[NBUS][NG];
    float ratio = -1.0f, sr = 0.0f;

    void reset(float rate, Rng& rng)
    {
        sr = rate; ratio = -1.0f;
        for (int w = 0; w < NG * 4; ++w)
        {
            const float a = 2.0f * kPi * rng.uni();
            x[w >> 2][w & 3] = std::cos(a); y[w >> 2][w & 3] = std::sin(a);
            // the twelve pedal wheels are cut with a richer wave: a little third harmonic (sin 3a = 3 sin a - 4 sin^3 a)
            const float h = w < 12 ? 0.16f : 0.0f;
            sa[w >> 2][w & 3] = w < NW ? 1.0f + 3.0f * h : 0.0f;
            sb[w >> 2][w & 3] = w < NW ? 4.0f * h : 0.0f;
        }
        std::memset(amp, 0, sizeof amp);
        std::memset(tgt, 0, sizeof tgt);
        tune(1.0f);
    }
    // the whole generator runs faster or slower: fine tune and the bend wheel (control rate; uses sin and cos)
    void tune(float r)
    {
        if (r == ratio) return;
        ratio = r;
        for (int w = 0; w < NG * 4; ++w)
        {
            const double a = 2.0 * kPiD * std::min(wheelHz(std::min(w, NW - 1)) * (double)r, 0.45 * (double)sr) / (double)sr;
            c[w >> 2][w & 3] = (float)std::cos(a); s[w >> 2][w & 3] = (float)std::sin(a);
            c16[w >> 2][w & 3] = (float)std::cos(a * TICK); s16[w >> 2][w & 3] = (float)std::sin(a * TICK);
        }
    }
    // n samples of the four buses. kAtk: how fast a contact comes on; kRel: how slowly a pedal note dies.
    void render(int n, float out[NBUS][TICK], float kAtk, float kRel)
    {
        v4 acc[NBUS][TICK];
        std::memset(acc, 0, sizeof acc);
        const v4 ka = splat(kAtk);
        for (int g = 0; g < NG; ++g)
        {
            bool use[NBUS], any = false;
            for (int b = 0; b < NBUS; ++b)
            {
                use[b] = false;
                for (int e = 0; e < 4; ++e) use[b] = use[b] || amp[b][g][e] > 1e-6f || tgt[b][g][e] > 0.0f;
                any = any || use[b];
            }
            v4 X = x[g], Y = y[g];
            if (!any)
            {
                // nobody listens: the wheel still turns
                if (n == TICK) { const v4 nx = X * c16[g] - Y * s16[g]; Y = X * s16[g] + Y * c16[g]; X = nx; }
                else for (int i = 0; i < n; ++i) { const v4 nx = X * c[g] - Y * s[g]; Y = X * s[g] + Y * c[g]; X = nx; }
            }
            else
            {
                const v4 C = c[g], S = s[g], A = sa[g], B = sb[g];
                v4 sig[TICK];
                for (int i = 0; i < n; ++i)
                {
                    sig[i] = Y * (A - B * Y * Y);
                    const v4 nx = X * C - Y * S;
                    Y = X * S + Y * C;
                    X = nx;
                }
                for (int b = 0; b < NBUS; ++b)
                {
                    if (!use[b]) continue;
                    v4 a = amp[b][g], k = ka;
                    const v4 t = tgt[b][g];
                    if (b == PD) for (int e = 0; e < 4; ++e) k[e] = t[e] < a[e] ? kRel : kAtk;
                    for (int i = 0; i < n; ++i) { a += k * (t - a); acc[b][i] += a * sig[i]; }
                    for (int e = 0; e < 4; ++e) if (t[e] <= 0.0f && a[e] < 1e-6f) a[e] = 0.0f;
                    amp[b][g] = a;
                }
            }
            const v4 r = splat(1.5f) - splat(0.5f) * (X * X + Y * Y);     // keep the phasor on the circle
            x[g] = X * r; y[g] = Y * r;
        }
        for (int b = 0; b < NBUS; ++b)
            for (int i = 0; i < n; ++i) out[b][i] = acc[b][i][0] + acc[b][i][1] + acc[b][i][2] + acc[b][i][3];
    }
};

// ---- keys -----------------------------------------------------------------------------------------------------------
struct Key {
    uint8_t presses = 0;          // how many MIDI notes hold this key down
    uint16_t closed = 0;          // contacts that touch their busbar now
    uint8_t wait[9] = {};         // ticks until each contact follows the key
    float vel = 1.0f;
};
struct Manual {
    Key key[NKEY];
    int contacts = 9, keys = NKEY;
    bool moving = false;
    int closedKeys = 0;

    void clear() { for (Key& k : key) k = Key{}; moving = false; closedKeys = 0; }
    void press(int k, float vel, Rng& rng, float ticksPerMs)
    {
        Key& q = key[k];
        if (q.presses++ > 0) return;
        q.vel = vel;
        const float spread = (0.4f + 3.2f * (1.0f - vel)) * ticksPerMs;      // a hard hit closes them almost together
        for (int c = 0; c < contacts; ++c) q.wait[c] = (uint8_t)std::min(200.0f, rng.uni() * spread);
        moving = true;
    }
    void release(int k, Rng& rng, float ticksPerMs)
    {
        Key& q = key[k];
        if (q.presses == 0 || --q.presses > 0) return;
        for (int c = 0; c < contacts; ++c) q.wait[c] = (uint8_t)std::min(200.0f, rng.uni() * 1.6f * ticksPerMs);
        moving = true;
    }
    // one tick: true when a contact changed
    bool step()
    {
        if (!moving) return false;
        bool changed = false, still = false;
        const uint16_t all = (uint16_t)((1u << contacts) - 1u);
        closedKeys = 0;
        for (int k = 0; k < keys; ++k)
        {
            Key& q = key[k];
            const uint16_t want = q.presses ? all : 0;
            if (q.closed != want)
                for (int c = 0; c < contacts; ++c)
                {
                    if (((q.closed ^ want) >> c & 1u) == 0) continue;
                    if (q.wait[c] > 0) { --q.wait[c]; still = true; continue; }
                    q.closed ^= (uint16_t)(1u << c);
                    changed = true;
                }
            if (q.closed) ++closedKeys;
        }
        moving = still;
        return changed;
    }
};

// ---- small parts ------------------------------------------------------------------------------------------------------
inline float hermite(const float* b, int mask, int w, float d)       // d samples ago, d >= 1; w is the newest sample
{
    const int di = (int)d;
    const float f = d - (float)di;
    const int i0 = w - di;
    const float xm1 = b[(i0 + 1) & mask], x0 = b[i0 & mask], x1 = b[(i0 - 1) & mask], x2 = b[(i0 - 2) & mask];
    const float c1 = 0.5f * (x1 - xm1), c2 = xm1 - 2.5f * x0 + 2.0f * x1 - 0.5f * x2, c3 = 0.5f * (x2 - xm1) + 1.5f * (x0 - x1);
    return ((c3 * f + c2) * f + c1) * f + x0;
}
inline float linear(const float* b, int mask, int w, float d)
{
    const int di = (int)d;
    const float f = d - (float)di;
    const float x0 = b[(w - di) & mask], x1 = b[(w - di - 1) & mask];
    return x0 + f * (x1 - x0);
}

struct Biquad {
    float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, z1 = 0, z2 = 0;
    void clear() { z1 = z2 = 0; }
    float run(float x) { const float y = b0 * x + z1; z1 = b1 * x - a1 * y + z2; z2 = b2 * x - a2 * y; return y; }
    void lowpass(float hz, float q, float sr)
    {
        const float w = 2.0f * kPi * std::min(hz, 0.45f * sr) / sr, cs = std::cos(w), al = std::sin(w) / (2.0f * q), n = 1.0f / (1.0f + al);
        b0 = (1.0f - cs) * 0.5f * n; b1 = (1.0f - cs) * n; b2 = b0; a1 = -2.0f * cs * n; a2 = (1.0f - al) * n;
    }
    void peak(float hz, float q, float db, float sr)
    {
        const float A = std::pow(10.0f, db / 40.0f), w = 2.0f * kPi * std::min(hz, 0.45f * sr) / sr, cs = std::cos(w), al = std::sin(w) / (2.0f * q);
        const float n = 1.0f / (1.0f + al / A);
        b0 = (1.0f + al * A) * n; b1 = -2.0f * cs * n; b2 = (1.0f - al * A) * n; a1 = b1; a2 = (1.0f - al / A) * n;
    }
};

// A valve stage, run at twice the sample rate between two half-band filters so its overtones do not fold back.
struct Valve {
    static constexpr int T = 16;                 // taps of the half-band's odd phase
    float c[T] = {}, in[32] = {}, e[32] = {}, o[32] = {};
    int w = 0;
    float dcIn = 0, dcOut = 0;

    Valve()
    {
        double sum = 0, h[T];
        for (int j = 0; j < T; ++j)
        {
            const double n = 2.0 * j - 15.0, t = n / 16.0;
            double i0 = 1.0, term = 1.0;         // Kaiser window, beta 7
            const double z = 7.0 * std::sqrt(std::max(0.0, 1.0 - t * t)) * 0.5;
            for (int k = 1; k < 24; ++k) { term *= (z / k) * (z / k); i0 += term; }
            h[j] = std::sin(kPiD * n * 0.5) / (kPiD * n) * i0;
            sum += h[j];
        }
        for (int j = 0; j < T; ++j) c[j] = (float)(h[j] / sum);       // the odd phase passes DC at exactly 1
    }
    void clear() { std::memset(in, 0, sizeof in); std::memset(e, 0, sizeof e); std::memset(o, 0, sizeof o); dcIn = dcOut = 0; }
    static float shape(float x)                  // close to tanh, no libm
    {
        if (x > 3.0f) return 1.0f;
        if (x < -3.0f) return -1.0f;
        const float x2 = x * x;
        return x * (27.0f + x2) / (27.0f + 9.0f * x2);
    }
    static float tube(float x, float bias) { return shape(x + bias) - shape(bias); }
    // x * pre into the valve, its output * post; bias makes it lopsided (even harmonics)
    float run(float x, float pre, float post, float bias)
    {
        w = (w + 1) & 31;
        in[w] = x * pre;
        float a = 0.0f;                           // the sample half way between: the half-band's odd phase
        for (int j = 0; j < T; ++j) a += c[j] * in[(w - j) & 31];
        e[w] = tube(a, bias);
        o[w] = tube(in[(w - 7) & 31], bias);
        float y = 0.5f * e[(w - 7) & 31];
        for (int j = 0; j < T; ++j) y += 0.5f * c[j] * o[(w - j) & 31];
        dcOut = y - dcIn + 0.9985f * dcOut;       // the lopsided valve leaves a little DC
        dcIn = y;
        return dcOut * post;
    }
};

struct Scanner {                                  // one manual's vibrato line
    float buf[1024] = {};
    int w = 0;
    float mix = 0.0f;
    void clear() { std::memset(buf, 0, sizeof buf); mix = 0.0f; }
};

struct Reverb {
    static constexpr int N = 8, LEN = 32768, MASK = LEN - 1;
    std::vector<float> buf, ap;
    int len[N] = {}, apLen[2] = {}, w = 0;
    float lp[N] = {}, g[N] = {}, rt = -1.0f, sr = 44100.0f;
    Reverb() : buf((size_t)N * LEN, 0.0f), ap(2 * 4096, 0.0f) {}
    void setup(float rate)
    {
        static const int prime[N] = { 1117, 1361, 1559, 1787, 1999, 2221, 2473, 2687 };
        sr = rate;
        for (int i = 0; i < N; ++i) len[i] = std::min(LEN - 2, (int)((float)prime[i] * rate / 44100.0f));
        apLen[0] = std::min(4000, (int)(142.0f * rate / 44100.0f)); apLen[1] = std::min(4000, (int)(379.0f * rate / 44100.0f));
        std::fill(buf.begin(), buf.end(), 0.0f); std::fill(ap.begin(), ap.end(), 0.0f);
        std::memset(lp, 0, sizeof lp);
        rt = -1.0f;
    }
    void decay(float seconds)
    {
        if (seconds == rt) return;
        rt = seconds;
        for (int i = 0; i < N; ++i) g[i] = std::pow(10.0f, -3.0f * (float)len[i] / (sr * seconds));
    }
    void run(float in, float damp, float& l, float& r)
    {
        for (int q = 0; q < 2; ++q)               // two short allpasses smear the click
        {
            float* a = ap.data() + q * 4096;
            const float d = a[(w - apLen[q]) & 4095], v = in - 0.6f * d;
            a[w & 4095] = v;
            in = d + 0.6f * v;
        }
        float o[N], sum = 0.0f;
        for (int i = 0; i < N; ++i)
        {
            const float x = buf[(size_t)i * LEN + (size_t)((w - len[i]) & MASK)];
            lp[i] += damp * (x - lp[i]);
            o[i] = lp[i];
            sum += o[i];
        }
        sum *= 2.0f / N;
        for (int i = 0; i < N; ++i)
            buf[(size_t)i * LEN + (size_t)(w & MASK)] = ((i & 1) ? -in : in) + g[i] * (o[(i + 1) & 7] - sum);
        w++;
        l = 0.32f * (o[0] - o[2] + o[4] - o[6]);
        r = 0.32f * (o[1] - o[3] + o[5] - o[7]);
    }
};

// The spinning cabinet. One rotor = an angle that speeds up and slows down with its own weight.
struct Rotor {
    float cs = 1.0f, sn = 0.0f, hz = 0.0f, turns = 0.0f;
    void spin(float target, float tau, float sr, int n)
    {
        hz += (target - hz) * std::min(1.0f, (float)n / (std::max(tau, 0.01f) * sr));
        if (std::fabs(hz) < 0.004f && target == 0.0f) hz = 0.0f;
    }
    void step(float sr)
    {
        const float a = 2.0f * kPi * hz / sr, c = 1.0f - 0.5f * a * a, s = a - a * a * a * (1.0f / 6.0f);
        const float nc = cs * c - sn * s;
        sn = cs * s + sn * c; cs = nc;
        const float r = 1.5f - 0.5f * (cs * cs + sn * sn);
        cs *= r; sn *= r;
        turns += hz / sr;
        if (turns >= 1.0f) turns -= 1.0f;
    }
};

struct Cabinet {
    static constexpr int LEN = 4096, MASK = LEN - 1;
    float horn[LEN] = {}, drum[LEN] = {};
    int w = 0;
    Rotor hornRotor, drumRotor;
    float lp1 = 0, lp2 = 0, dull[2] = {}, on = 1.0f, hornMix = 1.0f, drumMix = 1.0f;
    Biquad hornLp, hornPeak, directLp;
    Valve amp;
    float tone = -1.0f;

    void clear()
    {
        std::memset(horn, 0, sizeof horn); std::memset(drum, 0, sizeof drum);
        lp1 = lp2 = dull[0] = dull[1] = 0;
        hornLp.clear(); hornPeak.clear(); directLp.clear(); amp.clear();
        hornRotor = Rotor{}; drumRotor = Rotor{}; drumRotor.turns = 0.37f; drumRotor.cs = std::cos(2.0f * kPi * 0.37f); drumRotor.sn = std::sin(2.0f * kPi * 0.37f);
        tone = -1.0f;
    }
};

// ---- the organ ------------------------------------------------------------------------------------------------------
struct Organ {
    Ctl ctl;
    Wheels wheels;
    Manual man[3];
    Scanner scan[2];
    Valve preamp;
    Cabinet cab;
    Reverb reverb;
    Rng rng;

    // notes
    uint8_t where[16][128] = {}, keyOf[16][128] = {};
    bool sustained[16][128] = {};
    bool pedalDown = false;
    int bassNote = -1, bassKey = -1;
    float bend = 0.0f, wheelCC = -1.0f, exprCC = 1.0f;    // wheelCC < 0: the wheel has not been touched yet
    int speedOver = -1, lastSpeed = -1;

    // sound state
    bool dirty = true;
    int lastBars[3][9] = {};
    float seen[8] = {};
    bool seenPerc[2] = {};
    float percEnv = 0.0f;
    bool percArmed = true;
    float scanPhase = 0.0f, scanTri = 0.0f;
    float swellG = 0.0f, volG = 0.0f, lowLp = 0.0f, bassLp = 0.0f, trebLp = 0.0f, upG = 1.0f;
    float taper[NW] = {}, floorW[NW] = {};
    int tuneClock = 0;
    float level = 0.0f;                           // how loud it is now, for the picture
    long idle = 0;                                // samples since the last sound

    Organ() { man[2].contacts = 2; man[2].keys = NPED; }

    void reset(float sr)
    {
        ctl.sr = sr;
        rng.s = 0x2545F491u;
        wheels.reset(sr, rng);
        for (Manual& m : man) m.clear();
        for (Scanner& s : scan) s.clear();
        preamp.clear(); cab.clear(); reverb.setup(sr);
        std::memset(where, 0, sizeof where); std::memset(sustained, 0, sizeof sustained);
        pedalDown = false; bassNote = bassKey = -1;
        bend = 0.0f; wheelCC = -1.0f; exprCC = 1.0f; speedOver = -1; lastSpeed = -1; idle = 0;
        dirty = true; percEnv = 0.0f; percArmed = true;
        scanPhase = scanTri = 0.0f;
        swellG = volG = lowLp = bassLp = trebLp = 0.0f; upG = 1.0f;
        tuneClock = 0; level = 0.0f;
        for (int w = 0; w < NW; ++w) floorW[w] = 0.5f + rng.uni();
    }

    // ----- which key a note is -------------------------------------------------------------------------------------
    static int fold(int k, int top) { while (k < 0) k += 12; while (k > top) k -= 12; return k; }
    float ticksPerMs() const { return ctl.sr / (1000.0f * TICK); }

    void pressKey(int m, int k, float vel) { man[m].press(k, 1.0f - ctl.velo * (1.0f - vel), rng, ticksPerMs()); }
    void releaseKey(int m, int k) { man[m].release(k, rng, ticksPerMs()); }

    void bassFollow()                             // Split + Bass: the lowest key of the left hand also plays the pedals
    {
        int low = -1;
        if (ctl.manuals == 2)
            for (int n = 0; n < 128 && low < 0; ++n)
                for (int ch = 0; ch < 16; ++ch) if (where[ch][n] == 2) { low = n; break; }
        if (low == bassNote) return;
        if (bassKey >= 0) releaseKey(2, bassKey);
        bassNote = low;
        bassKey = low < 0 ? -1 : fold(low - 36, NPED - 1);
        if (bassKey >= 0) pressKey(2, bassKey, 1.0f);
    }

    void noteOn(int ch, int note, float vel)
    {
        if (where[ch][note]) noteOff(ch, note, true);
        int m = 0;
        if (ctl.manuals == 3) m = ch == 1 ? 1 : ch == 2 ? 2 : 0;
        else if (ctl.manuals > 0 && note < ctl.splitPt) m = 1;
        int k;
        if (m == 2) k = fold(note - 36, NPED - 1);
        else k = fold(note - 36 + ctl.transpose + 12 * (m == 0 ? ctl.upperOct : ctl.lowerOct), NKEY - 1);
        where[ch][note] = (uint8_t)(m + 1); keyOf[ch][note] = (uint8_t)k;
        sustained[ch][note] = false;
        pressKey(m, k, vel);
        if (m == 1) bassFollow();
    }
    void noteOff(int ch, int note, bool force = false)
    {
        if (!where[ch][note]) return;
        if (!force && pedalDown && ctl.pedalMode == 1) { sustained[ch][note] = true; return; }
        const int m = where[ch][note] - 1;
        where[ch][note] = 0; sustained[ch][note] = false;
        releaseKey(m, keyOf[ch][note]);
        if (m == 1) bassFollow();
    }
    void allOff()
    {
        for (int ch = 0; ch < 16; ++ch) for (int n = 0; n < 128; ++n) if (where[ch][n]) noteOff(ch, n, true);
    }
    int speedNow() const { return speedOver >= 0 ? speedOver : ctl.speed; }

    void midi(const mpc::MidiEvent& e)
    {
        const int ch = e.channel();
        if (e.isNoteOn()) { noteOn(ch, e.note() & 127, (float)e.velocity() / 127.0f); return; }
        if (e.isNoteOff()) { noteOff(ch, e.note() & 127); return; }
        if (e.isPitchBend()) { bend = (float)e.pitchBend() / 8192.0f; return; }
        if (!e.isController()) return;
        const int cc = e.controller(), v = e.controllerValue();
        if (cc == 1)
        {
            wheelCC = (float)v / 127.0f;
            if (ctl.wheelMode == 0) speedOver = v >= 64 ? 2 : 0;
        }
        else if (cc == 11) exprCC = (float)v / 127.0f;
        else if (cc == 64)
        {
            const bool down = v >= 64;
            if (down && !pedalDown && ctl.pedalMode == 0) speedOver = speedNow() == 2 ? 0 : 2;
            pedalDown = down;
            if (!down)
                for (int c2 = 0; c2 < 16; ++c2) for (int n = 0; n < 128; ++n) if (sustained[c2][n]) noteOff(c2, n, true);
        }
        else if (cc == 121) { bend = 0.0f; wheelCC = -1.0f; exprCC = 1.0f; }
        else if (cc == 120 || cc == 123) allOff();
    }

    // ----- what every wheel should be giving every bus, from the contacts that are closed -----------------------------
    static int wheelOf(int k, int offset)
    {
        int w = 12 + k + offset;
        if (w < 12) w += 12;                      // the 16' of the lowest octave folds up
        while (w >= NW) w -= 12;                  // the highest harmonics fold down
        return w;
    }
    void targets()
    {
        static constexpr int off[9] = { -12, 7, 0, 12, 19, 24, 28, 31, 36 };
        float t[NBUS][NW];
        std::memset(t, 0, sizeof t);
        float gain[3][9];
        for (int m = 0; m < 3; ++m)
            for (int c = 0; c < 9; ++c)
            {
                const int d = std::min(8, std::max(0, ctl.bars[m][c]));
                gain[m][c] = d ? std::pow(10.0f, -3.0f * (float)(8 - d) / 20.0f) : 0.0f;
            }
        if (ctl.perc) gain[0][8] = 0.0f;          // percussion borrows the 1' contact
        const int percOff = ctl.percThird ? 19 : 12;
        float percSum = 0.0f;
        for (int m = 0; m < 2; ++m)
            for (int k = 0; k < NKEY; ++k)
            {
                const Key& q = man[m].key[k];
                if (!q.closed) continue;
                for (int c = 0; c < 9; ++c)
                    if (q.closed >> c & 1u) t[m][wheelOf(k, off[c])] += gain[m][c] * q.vel;
                if (m == 0 && ctl.perc && (q.closed >> 8 & 1u)) { t[PK][wheelOf(k, percOff)] += 1.0f; percSum += 1.0f; }
            }
        for (int k = 0; k < NPED; ++k)
        {
            const Key& q = man[2].key[k];
            if (q.closed & 1u) t[PD][k] += gain[2][0];
            if (q.closed & 2u) t[PD][k + 12] += gain[2][1];
        }
        // struck once: the envelope fires when the first key lands and cannot fire again until every key is up
        if (percSum > 0.0f && percArmed) { percEnv = 1.0f; percArmed = false; }
        if (percSum == 0.0f && man[0].closedKeys == 0) percArmed = true;
        // leakage: a pickup also hears the wheel that shares its compartment (four octaves away) and its neighbours;
        // hum: a breath of every wheel while anything is held
        const float lk = ctl.leak * ctl.leak, bleed = ctl.hum * ctl.hum * 0.02f;
        for (int b = 0; b < 2; ++b)
        {
            float u[NW];
            const bool held = man[b].closedKeys > 0;
            for (int w = 0; w < NW; ++w)
            {
                float x = t[b][w];
                float wFar = (w >= 48 ? t[b][w - 48] : 0.0f) + (w + 48 < NW ? t[b][w + 48] : 0.0f);
                float wNear = (w > 0 ? t[b][w - 1] : 0.0f) + (w + 1 < NW ? t[b][w + 1] : 0.0f);
                x += lk * (0.05f * wFar + 0.018f * wNear);
                if (held) x += bleed * floorW[w];
                u[w] = x;
            }
            std::memcpy(t[b], u, sizeof u);
        }
        for (int b = 0; b < NBUS; ++b)
            for (int w = 0; w < NG * 4; ++w)
                wheels.tgt[b][w >> 2][w & 3] = w < NW ? t[b][w] * taper[w] : 0.0f;
    }

    void tapers()
    {
        for (int w = 0; w < NW; ++w)
        {
            const float roll = -0.11f * (float)std::max(0, w - 30);                  // the generator's own slope
            const float tilt = ctl.wheelTone * 7.0f * (float)(w - 45) / 45.0f;
            taper[w] = std::pow(10.0f, (roll + tilt) / 20.0f);
        }
    }

    // ----- n samples, n <= TICK ------------------------------------------------------------------------------------
    void process(float* outL, float* outR, int n)
    {
        const Ctl& c = ctl;
        const float sr = c.sr;

        // settings that change what the contacts mean
        bool barsMoved = std::memcmp(lastBars, c.bars, sizeof lastBars) != 0;
        const float key[8] = { c.leak, c.hum, c.wheelTone, c.velo, 0, 0, 0, 0 };
        const bool percNow[2] = { c.perc, c.percThird };
        if (key[2] != seen[2] || taper[0] == 0.0f) tapers();
        if (barsMoved || std::memcmp(key, seen, sizeof key) != 0 || std::memcmp(percNow, seenPerc, sizeof percNow) != 0)
        {
            std::memcpy(lastBars, c.bars, sizeof lastBars); std::memcpy(seen, key, sizeof key); std::memcpy(seenPerc, percNow, sizeof percNow);
            dirty = true;
        }
        if (c.speed != lastSpeed) { lastSpeed = c.speed; speedOver = -1; }
        if (c.manuals != 2 && bassKey >= 0) bassFollow();

        bool moved = false;
        for (Manual& m : man) moved = m.step() || moved;
        if (moved || dirty) { targets(); dirty = false; }

        // the generator's speed: fine tune and bend. sin and cos, so only now and then while the wheel moves.
        if (--tuneClock <= 0)
        {
            tuneClock = 4;
            wheels.tune(std::pow(2.0f, (c.tune * 0.01f + bend * c.bendRange) / 12.0f));
        }

        float bus[NBUS][TICK];
        const float clickT = 0.00003f + (1.0f - c.click) * (1.0f - c.click) * 0.0045f;
        wheels.render(n, bus, timeCoef(clickT, sr), timeCoef(0.004f + c.pedSus * c.pedSus * 1.6f, sr));

        // Nothing held and the room has rung out for ten seconds: only the wheels and the rotors keep turning.
        const bool held = man[0].closedKeys + man[1].closedKeys + man[2].closedKeys > 0 || man[0].moving || man[1].moving || man[2].moving;
        if (held || level > 2e-6f) idle = 0; else idle += n;
        if (idle > (long)(10.0f * sr))
        {
            const int spd = speedNow();
            const float ht = spd == 2 ? c.fastRate : spd == 0 ? c.slowRate : 0.0f;
            const float dt = (spd == 2 && !c.drumSlow ? c.fastRate : spd == 1 ? 0.0f : c.slowRate) * 0.86f;
            cab.hornRotor.spin(ht, (ht > cab.hornRotor.hz ? 0.28f : 0.40f) * std::max(0.1f, c.inertia), sr, n);
            cab.drumRotor.spin(dt, (dt > cab.drumRotor.hz ? 1.5f : 1.2f) * std::max(0.1f, c.inertia), sr, n);
            for (int i = 0; i < n; ++i) { cab.hornRotor.step(sr); cab.drumRotor.step(sr); outL[i] = outR[i] = 0.0f; }
            level = 0.0f;
            return;
        }

        // ---- scanner vibrato ----
        static constexpr float depthMs[3] = { 0.30f, 0.62f, 1.00f };
        const float depth = depthMs[std::min(2, c.vib / 2)] * 0.001f * sr * c.vibDepth;
        const bool chorus = (c.vib & 1) != 0;
        const float scanInc = 6.87f / sr, triK = onePole(60.0f, sr), mixK = timeCoef(0.01f, sr);
        const float want[2] = { c.vibUp ? 1.0f : 0.0f, c.vibLo ? 1.0f : 0.0f };

        // ---- percussion, swell, tone ----
        const float percK = std::exp(-1.0f / ((c.percFast ? 0.11f : 0.36f) * sr));
        const float percG = (c.percSoft ? 0.5f : 1.0f) * c.percLevel * 2.2f;
        const float upWant = c.perc && !c.percSoft ? 0.72f : 1.0f;                    // Normal percussion takes the drawbars down
        float sw = sat(c.swell * exprCC * (c.wheelMode == 1 && wheelCC >= 0.0f ? 0.15f + 0.85f * wheelCC : 1.0f));
        const float swWant = 0.03f + 0.97f * sw * sw;
        const float gK = timeCoef(0.012f, sr);
        const float lowK = onePole(180.0f, sr), bassK = onePole(280.0f, sr), trebK = onePole(2600.0f, sr);
        const float bassG = std::pow(10.0f, c.bassDb / 20.0f) - 1.0f, trebG = std::pow(10.0f, c.trebleDb / 20.0f) - 1.0f;
        const float unit = 0.05f;
        const float d = c.drive, pre = 1.0f + d * d * 22.0f, post = 1.0f / (1.0f + d * 2.6f + d * d * 3.0f);
        const bool driven = d > 0.004f;
        // headroom: a chord is several times one key, so at low Drive the valve sees much less of it (same level for a
        // quiet signal). Without this the keys intermodulate and a chord sounds broken up even at a quarter Drive.
        const float room = 0.06f + 0.94f * d * d * d;

        // ---- cabinet ----
        const int sp = speedNow();
        const float in = std::max(0.1f, c.inertia);
        const float hornT = sp == 2 ? c.fastRate : sp == 0 ? c.slowRate : 0.0f;
        const float drumT = (sp == 2 && !c.drumSlow ? c.fastRate : sp == 1 ? 0.0f : c.slowRate) * 0.86f;
        cab.hornRotor.spin(hornT, (hornT > cab.hornRotor.hz ? 0.28f : 0.40f) * in, sr, n);
        cab.drumRotor.spin(drumT, (drumT > cab.drumRotor.hz ? 1.5f : 1.2f) * in, sr, n);
        if (cab.tone != c.hornTone)
        {
            cab.tone = c.hornTone;
            cab.hornLp.lowpass(3200.0f * std::pow(3.0f, c.hornTone), 0.8f, sr);
            cab.hornPeak.peak(1350.0f, 1.1f, 4.0f, sr);
            cab.directLp.lowpass(6500.0f, 0.7f, sr);
        }
        const float xK = onePole(800.0f, sr), dullK = onePole(1700.0f, sr);
        const float psi = c.micWidth * 0.5f * kPi, cp = std::cos(psi), spn = std::sin(psi);
        const float hornDepth = 0.00105f * sr * c.doppler, drumDepth = 0.00045f * sr * c.doppler;
        const float hornAm = 0.78f - 0.5f * c.micDist, drumAm = 0.42f - 0.22f * c.micDist;
        const float refl = 0.22f + 0.3f * c.micDist, reflBase = 0.0017f * sr, base = 2.0f;
        const float cross = 0.08f + 0.3f * c.micDist;
        const float gh = std::pow(10.0f, c.balance * 6.0f / 20.0f), gd = std::pow(10.0f, -c.balance * 6.0f / 20.0f);
        const float cd = c.cabDrive, cpre = 1.0f + cd * cd * 14.0f, cpost = 1.0f / (1.0f + cd * 2.0f + cd * cd * 1.6f);
        const float onWant = c.rotary ? 1.0f : 0.0f;

        // ---- room ----
        reverb.decay(0.5f + c.rsize * c.rsize * 4.5f);
        const float damp = onePole(9000.0f * std::pow(0.18f, c.rdamp), sr);
        const float wet = c.rmix * c.rmix * 1.6f;
        const float side = c.width;

        float peak = 0.0f;
        for (int i = 0; i < n; ++i)
        {
            scanPhase += scanInc; if (scanPhase >= 1.0f) scanPhase -= 1.0f;
            scanTri += triK * ((scanPhase < 0.5f ? 2.0f * scanPhase : 2.0f - 2.0f * scanPhase) - scanTri);
            float manual[2];
            for (int m = 0; m < 2; ++m)
            {
                Scanner& s = scan[m];
                const float x = bus[m][i];
                s.w = (s.w + 1) & 1023;
                s.buf[s.w] = x;
                s.mix += mixK * (want[m] - s.mix);
                if (s.mix < 0.0005f) { manual[m] = x; continue; }
                float v = hermite(s.buf, 1023, s.w, 2.0f + depth * scanTri) * (1.0f - 0.1f * scanTri);
                if (chorus) v = 0.62f * (x + v);
                manual[m] = x + s.mix * (v - x);
            }
            percEnv *= percK;
            upG += gK * (upWant - upG);
            float x = (manual[0] * upG + manual[1] + bus[PD][i] * 1.15f + bus[PK][i] * percEnv * percG) * unit;

            // swell: quiet keeps its bass, as the pedal's tone circuit does
            swellG += gK * (swWant - swellG);
            lowLp += lowK * (x - lowLp);
            x = swellG * x + (std::sqrt(swellG) - swellG) * 0.5f * lowLp;
            bassLp += bassK * (x - bassLp);
            trebLp += trebK * (x - trebLp);
            x += bassG * bassLp + trebG * (x - trebLp);
            if (driven) x = preamp.run(x * room, pre, post, 0.18f) / room;

            // cabinet
            float l, r;
            cab.on += gK * (onWant - cab.on);
            if (cab.on > 0.0005f)
            {
                float y = x;
                if (cd > 0.004f) y = cab.amp.run(y, cpre, cpost, 0.1f);
                cab.lp1 += xK * (y - cab.lp1);
                cab.lp2 += xK * (cab.lp1 - cab.lp2);
                const float lowBand = cab.lp2, highBand = cab.hornPeak.run(cab.hornLp.run(y - cab.lp2));
                cab.w = (cab.w + 1) & Cabinet::MASK;
                cab.horn[cab.w] = highBand;
                cab.drum[cab.w] = lowBand;
                cab.hornRotor.step(sr);
                cab.drumRotor.step(sr);
                float mic[2];
                // a rotor that is shut off: its band still sounds, straight and unmoved
                cab.hornMix += gK * ((c.hornOn ? 1.0f : 0.0f) - cab.hornMix);
                cab.drumMix += gK * ((c.drumOn ? 1.0f : 0.0f) - cab.drumMix);
                for (int m = 0; m < 2; ++m)
                {
                    const float sg = m ? 1.0f : -1.0f;
                    // cos of (rotor angle - mic angle); the drum turns the other way
                    const float ch = cab.hornRotor.cs * cp + sg * cab.hornRotor.sn * spn;
                    const float cdm = cab.drumRotor.cs * cp - sg * cab.drumRotor.sn * spn;
                    const float face = 0.5f + 0.5f * ch;
                    float h = hermite(cab.horn, Cabinet::MASK, cab.w, base + hornDepth * (1.0f - face));
                    cab.dull[m] += dullK * (h - cab.dull[m]);
                    h = cab.dull[m] + (h - cab.dull[m]) * (0.3f + 0.7f * face * face);          // off axis the horn is dull
                    h *= 1.0f - hornAm * (1.0f - face);
                    h += refl * hermite(cab.horn, Cabinet::MASK, cab.w, base + reflBase + hornDepth * face);   // off the back wall
                    const float df = 0.5f + 0.5f * cdm;
                    const float dr = linear(cab.drum, Cabinet::MASK, cab.w, base + drumDepth * (1.0f - df)) * (1.0f - drumAm * (1.0f - df));
                    const float hs = highBand + cab.hornMix * (h - highBand), ds = lowBand + cab.drumMix * (dr - lowBand);
                    mic[m] = hs * gh * 1.25f + ds * gd * 1.1f;
                }
                l = mic[0] + cross * mic[1];
                r = mic[1] + cross * mic[0];
                const float norm = 1.0f / (1.0f + cross);
                l *= norm; r *= norm;
                if (cab.on < 0.9995f) { const float dry = cab.directLp.run(x); l = dry + cab.on * (l - dry); r = dry + cab.on * (r - dry); }
            }
            else l = r = cab.directLp.run(x);

            // room, width, volume
            float rl, rr;
            reverb.run((l + r) * 0.5f, damp, rl, rr);
            l += wet * rl; r += wet * rr;
            const float mid = 0.5f * (l + r), sd = 0.5f * (l - r) * side;
            volG += gK * (c.volume - volG);
            l = (mid + sd) * volG; r = (mid - sd) * volG;
            // the last guard: clean to 0.75, never past 1
            auto guard = [](float v) { const float a = std::fabs(v); if (a <= 0.75f) return v; const float o = 0.75f + 0.25f * Valve::shape((a - 0.75f) * 4.0f); return v < 0 ? -o : o; };
            outL[i] = guard(l); outR[i] = guard(r);
            peak = std::max(peak, std::max(std::fabs(l), std::fabs(r)));
        }
        level += (peak - level) * (peak > level ? 1.0f : std::min(1.0f, (float)n / (0.3f * sr)));
    }
};

}  // namespace dz
