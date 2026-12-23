// GreasyCratez Drawbarz: a tonewheel drawbar organ with a spinning speaker cabinet. SPDX-License-Identifier: MIT
// Copyright (c) 2026 GreasyCratez
//
// Signal flow (the organ is src/dz_engine.h):
//   MIDI -> keys of the upper manual, the lower manual and the bass pedals (one keyboard split in two or three, or
//   three MIDI channels). Each key closes nine contacts onto its manual's busbars; each contact switches one of the 91
//   always-turning tonewheels in at the level of its drawbar (16' 5 1/3' 8' 4' 2 2/3' 2' 1 3/5' 1 1/3' 1').
//   upper + lower -> scanner vibrato / chorus (each manual has its own switch)
//   + pedals + percussion (second or third harmonic, struck once until all keys are up)
//   -> swell pedal -> bass / treble -> valve preamp (Drive) -> spinning cabinet (horn + drum, slow / brake / fast,
//      two microphones) or straight out -> reverb -> width -> volume -> out.
//
// Parameters (the list, order and ids live in tools/panel.py, which writes src/dz_params.h; never reorder them):
//   0 Volume (the MPC nudges parameter 0 on every load, so it is the harmless one), then UPPER (nine drawbars, rotor
//   speed, drive, swell, the four percussion tabs), LOWER (nine drawbars, two pedal drawbars, how the keys are shared),
//   TONE (key click, leakage, wheel tone, the scanner, the preamp), ROTARY (the cabinet) and ROOM (reverb, tuning,
//   what the mod wheel and the sustain pedal do). Then Horn View and Drum View (no longer used: the pictures are
//   still; kept so the order does not move), then Horn On and Drum On (tap a cabinet window to shut that rotor off).
//
// Realtime: no allocation, locks, files or logging in process(). The engine is built in the constructor.
#include "dz_engine.h"
#include "dz_params.h"
#include "dz_bank.h"
#include "gc_preset_report.h"

#include <memory>

using namespace dz;

class Drawbarz : public mpc::Plugin {
    std::unique_ptr<Organ> organ;
    std::atomic<bool> clear{true};
    float sr = 44100.0f;

    static mpc::PluginInfo infoForHost() {
        mpc::PluginInfo i;
        i.name = "Drawbarz";
        i.vendor = "GreasyCratez";
        i.isInstrument = true;
        i.uniqueId = MPC_FOURCC('D', 'r', 'b', 'z');     // == "uid" in plugin.json
        i.version = 1000;                               // 0.1.0 = X*10000 + Y*1000 + Z*10
        i.numInputs = 0;
        i.numOutputs = 2;
        i.tailSamples = 441000;
        return i;
    }
    static int pick(float x, int n) { return std::min(n - 1, std::max(0, int(x + 0.5f))); }
    static int whole(float x) { return int(std::floor(x + 0.5f)); }

    // ---- parameters -> the organ's settings, once a block ---------------------------------------------------
    void derive(const float* p) {
        Ctl& c = organ->ctl;
        c.sr = sr;
        for (int j = 0; j < 9; j++) { c.bars[0][j] = whole(p[ku1 + j]); c.bars[1][j] = whole(p[kl1 + j]); }
        c.bars[2][0] = whole(p[kp1]); c.bars[2][1] = whole(p[kp2]);
        c.perc = p[kperc] > 0.5f; c.percSoft = pick(p[kpercvol], 2) == 1; c.percFast = pick(p[kpercdec], 2) == 1;
        c.percThird = pick(p[kpercharm], 2) == 1; c.percLevel = p[kperclevel] * 0.01f;
        c.vib = pick(p[kvib], 6); c.vibUp = p[kvibup] > 0.5f; c.vibLo = p[kviblo] > 0.5f; c.vibDepth = p[kvibdepth] * 0.01f;
        c.speed = pick(p[kspeed], 3);
        c.drive = p[kdrive] * 0.01f; c.swell = p[kswell] * 0.01f; c.bassDb = p[kbass]; c.trebleDb = p[ktreble];
        c.click = p[kclick] * 0.01f; c.leak = p[kleak] * 0.01f; c.wheelTone = p[kwheeltone] * 0.01f;
        c.hum = p[khum] * 0.01f; c.velo = p[kvelo] * 0.01f;
        c.manuals = pick(p[kmanuals], 4); c.splitPt = whole(p[ksplitpt]);
        c.upperOct = whole(p[kupperoct]); c.lowerOct = whole(p[kloweroct]); c.transpose = whole(p[ktranspose]);
        c.pedSus = p[kpedsus] * 0.01f;
        c.slowRate = p[kslowrate]; c.fastRate = p[kfastrate]; c.inertia = p[kinertia] * 0.01f;
        c.rotary = p[krotary] > 0.5f; c.hornOn = p[khornon] > 0.5f; c.drumOn = p[kdrumon] > 0.5f; c.drumSlow = pick(p[kdrum], 2) == 1;
        c.balance = p[kbalance] * 0.01f; c.hornTone = p[khorntone] * 0.01f; c.micWidth = p[kmicwidth] * 0.01f;
        c.micDist = p[kmicdist] * 0.01f; c.doppler = p[kdoppler] * 0.01f; c.cabDrive = p[kcabdrive] * 0.01f;
        c.rmix = p[krmix] * 0.01f; c.rsize = p[krsize] * 0.01f; c.rdamp = p[krdamp] * 0.01f;
        c.tune = p[ktune]; c.bendRange = float(whole(p[kbend])); c.width = p[kwidth] * 0.01f;
        c.volume = std::pow(10.0f, p[kvolume] / 20.0f) * kMaster;
        c.wheelMode = pick(p[kwheel], 3); c.pedalMode = pick(p[kpedal], 3);
    }
    static constexpr float kMaster = 1.6f;

  public:
    Drawbarz() : mpc::Plugin(infoForHost()), organ(std::make_unique<Organ>()) {
        std::vector<float> seed(Count);
        for (int j = 0; j < Count; j++) {
            auto d = descriptor(j);
            if (j == khornview || j == kdrumview) d.automatable = false;
            addParam(d);
            seed[j] = d.def;
        }
        for (const auto& program : factoryBank) {
            std::vector<float> v = seed;
            for (int j = 0; j < program.count; j++) v[program.values[j].id] = program.values[j].value;
            addProgram(program.name, v);
        }
        organ->reset(sr);
    }

    bool formatValue(int index, float value, std::string& out) override {
        if (index == khornview || index == kdrumview) { out.clear(); return true; }   // unused: no text
        char b[32];
        const int n = whole(value);
        if (index == ksplitpt) {                                          // the MPC's octaves: 60 = C3
            static const char* const k[12] = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"};
            std::snprintf(b, sizeof b, "%s%d", k[n % 12], n / 12 - 2); out = b; return true;
        }
        if (index == kupperoct || index == kloweroct) { std::snprintf(b, sizeof b, "%+d", n); out = n ? b : "0"; return true; }
        if (index == kwheeltone) {
            if (n == 0) out = "Stock"; else { std::snprintf(b, sizeof b, "%s %d", n < 0 ? "Mellow" : "Bright", std::abs(n)); out = b; }
            return true;
        }
        if (index == kbalance) {
            if (n == 0) out = "Even"; else { std::snprintf(b, sizeof b, "%s %d", n < 0 ? "Drum" : "Horn", std::abs(n)); out = b; }
            return true;
        }
        if (index == kbend && n == 0) { out = "Off"; return true; }
        if (index == ktranspose) { std::snprintf(b, sizeof b, "%+d st", n); out = n ? b : "0 st"; return true; }
        // the MPC shows only this text, never the unit beside it: so the unit goes in the text
        const std::string& u = param(index).unit;
        if (u.empty()) return false;
        out = param(index).display(value) + " " + u;
        return true;
    }
    void prepare(double, int) override { reset(); }
    void reset() override { clear.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override {
        if (ctx.numOutputs < 1) return;
        float p[Count];
        for (int j = 0; j < Count; j++) {
            const float x = get(j);
            p[j] = std::isfinite(x) ? x : param(j).def;
        }
        const float rate = ctx.sampleRate >= 16000 && ctx.sampleRate <= 192000 ? float(ctx.sampleRate) : 44100.0f;
        if (clear.exchange(false, std::memory_order_acq_rel) || sr != rate) {
            sr = rate;
            organ->reset(sr);
        }
        derive(p);
        int event = 0, done = 0;
        while (done < ctx.numFrames) {
            while (event < ctx.numMidiEvents && ctx.midi[event].sampleOffset <= done) organ->midi(ctx.midi[event++]);
            int n = std::min(TICK, ctx.numFrames - done);
            if (event < ctx.numMidiEvents) n = std::min(n, std::max(1, ctx.midi[event].sampleOffset - done));
            float l[TICK], r[TICK];
            organ->process(l, r, n);
            for (int i = 0; i < n; i++) {
                ctx.outputs[0][done + i] = l[i];
                if (ctx.numOutputs > 1) ctx.outputs[1][done + i] = r[i];
            }
            done += n;
        }
        while (event < ctx.numMidiEvents) organ->midi(ctx.midi[event++]);
    }

    // for the probe
    Organ& engine() { return *organ; }
};
GC_PLUGIN_ENTRY(Drawbarz)
