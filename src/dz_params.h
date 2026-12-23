// Written by tools/panel.py: do not edit. The order and the ids are permanent.
#pragma once
#include "mpc_plugin.h"
namespace dz {
enum Param { kvolume, ku1, ku2, ku3, ku4, ku5, ku6, ku7, ku8, ku9, kspeed, kdrive, kswell, kperc, kpercvol, kpercdec, kpercharm, kl1, kl2, kl3, kl4, kl5, kl6, kl7, kl8, kl9, kp1, kp2, kpedsus, kmanuals, ksplitpt, kupperoct, kloweroct, kclick, kleak, kwheeltone, kperclevel, kvib, kvibup, kviblo, kvibdepth, kbass, ktreble, kslowrate, kfastrate, kinertia, krotary, kbalance, khorntone, kdrum, kmicwidth, kmicdist, kdoppler, kcabdrive, krmix, krsize, krdamp, ktune, ktranspose, kbend, kwidth, kwheel, kpedal, kvelo, khum, khornview, kdrumview, khornon, kdrumon, Count };
constexpr int kSound = khornview, kRotorFrames = 20;
inline mpc::Param descriptor(int i) {
    switch (i) {
    case 0: return mpc::floatParam("volume","Volume",-40.000000f,6.000000f,-8.000000f,"dB",1);
    case 1: return mpc::intParam("u1","Upper 16'",0,8,8,"");
    case 2: return mpc::intParam("u2","Upper 5 1/3'",0,8,8,"");
    case 3: return mpc::intParam("u3","Upper 8'",0,8,8,"");
    case 4: return mpc::intParam("u4","Upper 4'",0,8,0,"");
    case 5: return mpc::intParam("u5","Upper 2 2/3'",0,8,0,"");
    case 6: return mpc::intParam("u6","Upper 2'",0,8,0,"");
    case 7: return mpc::intParam("u7","Upper 1 3/5'",0,8,0,"");
    case 8: return mpc::intParam("u8","Upper 1 1/3'",0,8,0,"");
    case 9: return mpc::intParam("u9","Upper 1'",0,8,0,"");
    case 10: return mpc::choiceParam("speed","Rotor Speed",{"Slow","Brake","Fast"},0);
    case 11: return mpc::floatParam("drive","Drive",0.000000f,100.000000f,25.000000f,"%",0);
    case 12: return mpc::floatParam("swell","Swell",0.000000f,100.000000f,100.000000f,"%",0);
    case 13: return mpc::boolParam("perc","Percussion",true);
    case 14: return mpc::choiceParam("percvol","Perc Volume",{"Normal","Soft"},0);
    case 15: return mpc::choiceParam("percdec","Perc Decay",{"Slow","Fast"},1);
    case 16: return mpc::choiceParam("percharm","Perc Harmonic",{"Second","Third"},1);
    case 17: return mpc::intParam("l1","Lower 16'",0,8,0,"");
    case 18: return mpc::intParam("l2","Lower 5 1/3'",0,8,0,"");
    case 19: return mpc::intParam("l3","Lower 8'",0,8,6,"");
    case 20: return mpc::intParam("l4","Lower 4'",0,8,6,"");
    case 21: return mpc::intParam("l5","Lower 2 2/3'",0,8,0,"");
    case 22: return mpc::intParam("l6","Lower 2'",0,8,0,"");
    case 23: return mpc::intParam("l7","Lower 1 3/5'",0,8,0,"");
    case 24: return mpc::intParam("l8","Lower 1 1/3'",0,8,0,"");
    case 25: return mpc::intParam("l9","Lower 1'",0,8,0,"");
    case 26: return mpc::intParam("p1","Pedal 16'",0,8,7,"");
    case 27: return mpc::intParam("p2","Pedal 8'",0,8,4,"");
    case 28: return mpc::floatParam("pedsus","Pedal Sustain",0.000000f,100.000000f,20.000000f,"%",0);
    case 29: return mpc::choiceParam("manuals","Manuals",{"Upper Only","Split","Split + Bass","3 Channels"},0);
    case 30: return mpc::intParam("splitpt","Split Point",36,84,60,"");
    case 31: return mpc::intParam("upperoct","Upper Octave",-2,2,0,"");
    case 32: return mpc::intParam("loweroct","Lower Octave",-2,2,1,"");
    case 33: return mpc::floatParam("click","Key Click",0.000000f,100.000000f,45.000000f,"%",0);
    case 34: return mpc::floatParam("leak","Leakage",0.000000f,100.000000f,25.000000f,"%",0);
    case 35: return mpc::floatParam("wheeltone","Wheel Tone",-100.000000f,100.000000f,0.000000f,"",0);
    case 36: return mpc::floatParam("perclevel","Perc Level",0.000000f,200.000000f,100.000000f,"%",0);
    case 37: return mpc::choiceParam("vib","Vibrato",{"V-1","C-1","V-2","C-2","V-3","C-3"},5);
    case 38: return mpc::boolParam("vibup","Vibrato Upper",true);
    case 39: return mpc::boolParam("viblo","Vibrato Lower",false);
    case 40: return mpc::floatParam("vibdepth","Scanner Depth",0.000000f,200.000000f,100.000000f,"%",0);
    case 41: return mpc::floatParam("bass","Bass",-12.000000f,12.000000f,0.000000f,"dB",1);
    case 42: return mpc::floatParam("treble","Treble",-12.000000f,12.000000f,0.000000f,"dB",1);
    case 43: return mpc::logParam("slowrate","Slow Rate",0.200000f,2.500000f,0.800000f,"Hz",2);
    case 44: return mpc::logParam("fastrate","Fast Rate",3.000000f,10.000000f,6.700000f,"Hz",2);
    case 45: return mpc::floatParam("inertia","Inertia",10.000000f,300.000000f,100.000000f,"%",0);
    case 46: return mpc::boolParam("rotary","Rotary",true);
    case 47: return mpc::floatParam("balance","Horn / Drum",-100.000000f,100.000000f,0.000000f,"",0);
    case 48: return mpc::floatParam("horntone","Horn Tone",0.000000f,100.000000f,50.000000f,"%",0);
    case 49: return mpc::choiceParam("drum","Drum",{"Spins","Stays Slow"},0);
    case 50: return mpc::floatParam("micwidth","Mic Width",0.000000f,100.000000f,75.000000f,"%",0);
    case 51: return mpc::floatParam("micdist","Mic Distance",0.000000f,100.000000f,35.000000f,"%",0);
    case 52: return mpc::floatParam("doppler","Doppler",0.000000f,200.000000f,100.000000f,"%",0);
    case 53: return mpc::floatParam("cabdrive","Cab Drive",0.000000f,100.000000f,0.000000f,"%",0);
    case 54: return mpc::floatParam("rmix","Reverb",0.000000f,100.000000f,12.000000f,"%",0);
    case 55: return mpc::floatParam("rsize","Reverb Size",0.000000f,100.000000f,50.000000f,"%",0);
    case 56: return mpc::floatParam("rdamp","Reverb Damp",0.000000f,100.000000f,45.000000f,"%",0);
    case 57: return mpc::floatParam("tune","Fine Tune",-100.000000f,100.000000f,0.000000f,"ct",1);
    case 58: return mpc::intParam("transpose","Transpose",-12,12,0,"st");
    case 59: return mpc::intParam("bend","Bend Range",0,12,2,"st");
    case 60: return mpc::floatParam("width","Width",0.000000f,150.000000f,100.000000f,"%",0);
    case 61: return mpc::choiceParam("wheel","Mod Wheel",{"Speed","Swell","Off"},0);
    case 62: return mpc::choiceParam("pedal","Sustain Pedal",{"Speed","Sustain","Off"},0);
    case 63: return mpc::floatParam("velo","Velocity",0.000000f,100.000000f,0.000000f,"%",0);
    case 64: return mpc::floatParam("hum","Hum",0.000000f,100.000000f,5.000000f,"%",0);
    case 65: return mpc::intParam("hornview","Horn View",0,19,0,"");
    case 66: return mpc::intParam("drumview","Drum View",0,19,0,"");
    case 67: return mpc::boolParam("hornon","Horn On",true);
    case 68: return mpc::boolParam("drumon","Drum On",true);
    default: return {};
    }
}
}
