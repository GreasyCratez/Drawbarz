// Written by tools/bank.py: do not edit.
#pragma once
#include "dz_params.h"
namespace dz {
struct BankValue { int id; float value; };
struct BankProgram { const char* name; int count; BankValue values[48]; };
static const BankProgram factoryBank[] = {
    {"First Three Out", 10, {{ku1, 8}, {ku2, 8}, {ku3, 8}, {ku4, 0}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kvolume, -6.2f}}},
    {"Blue Hour", 14, {{ku1, 8}, {ku2, 3}, {ku3, 8}, {ku4, 0}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kpercharm, 0}, {kpercvol, 1}, {kdrive, 18}, {krmix, 16}, {kvolume, -6.6f}}},
    {"Full Tilt", 15, {{ku1, 8}, {ku2, 8}, {ku3, 8}, {ku4, 8}, {ku5, 8}, {ku6, 8}, {ku7, 8}, {ku8, 8}, {ku9, 8}, {kperc, 0}, {kspeed, 2}, {kdrive, 58}, {kclick, 60}, {kleak, 35}, {kvolume, -17.2f}}},
    {"Gospel Shout", 15, {{ku1, 8}, {ku2, 8}, {ku3, 8}, {ku4, 8}, {ku5, 0}, {ku6, 8}, {ku7, 0}, {ku8, 0}, {ku9, 8}, {kperc, 0}, {kspeed, 2}, {kdrive, 42}, {kvib, 5}, {krmix, 18}, {kvolume, -14.7f}}},
    {"Sunday Morning", 15, {{ku1, 8}, {ku2, 0}, {ku3, 8}, {ku4, 8}, {ku5, 0}, {ku6, 8}, {ku7, 0}, {ku8, 0}, {ku9, 8}, {kperc, 0}, {kdrive, 12}, {kvib, 3}, {krmix, 22}, {kclick, 30}, {kvolume, -8.6f}}},
    {"Night Train", 13, {{ku1, 8}, {ku2, 0}, {ku3, 0}, {ku4, 0}, {ku5, 0}, {ku6, 0}, {ku7, 8}, {ku8, 8}, {ku9, 8}, {kperc, 0}, {kdrive, 20}, {kclick, 55}, {kvolume, -5.9f}}},
    {"Whistle Stop", 15, {{ku1, 8}, {ku2, 0}, {ku3, 0}, {ku4, 0}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 8}, {kperc, 0}, {kvibup, 0}, {kdrive, 10}, {kclick, 50}, {krmix, 15}, {kvolume, -1.6f}}},
    {"Single Eight", 16, {{ku1, 0}, {ku2, 0}, {ku3, 8}, {ku4, 0}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kperc, 0}, {kvibup, 0}, {kclick, 20}, {kleak, 8}, {kdrive, 0}, {khum, 0}, {kvolume, 0.2f}}},
    {"Slow Burn", 16, {{ku1, 8}, {ku2, 8}, {ku3, 8}, {ku4, 6}, {ku5, 3}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kperc, 0}, {kdrive, 72}, {kcabdrive, 30}, {kclick, 65}, {kleak, 40}, {kvib, 1}, {kvolume, -14.1f}}},
    {"Dirt Road", 18, {{ku1, 8}, {ku2, 8}, {ku3, 8}, {ku4, 8}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kperc, 0}, {kdrive, 88}, {kcabdrive, 55}, {kbass, 2}, {ktreble, -2}, {khorntone, 38}, {kclick, 70}, {kleak, 45}, {kvolume, -13.1f}}},
    {"Parked Rotor", 16, {{ku1, 8}, {ku2, 8}, {ku3, 8}, {ku4, 0}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kperc, 0}, {kspeed, 1}, {kdrive, 62}, {kvibup, 0}, {kclick, 60}, {kmicwidth, 40}, {kvolume, -11.6f}}},
    {"Stack Heat", 16, {{ku1, 8}, {ku2, 8}, {ku3, 8}, {ku4, 8}, {ku5, 8}, {ku6, 8}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kperc, 0}, {kspeed, 2}, {kdrive, 75}, {kcabdrive, 40}, {kfastrate, 7.4f}, {kmicdist, 20}, {kvolume, -14.5f}}},
    {"Theatre Hush", 17, {{ku1, 0}, {ku2, 0}, {ku3, 8}, {ku4, 5}, {ku5, 0}, {ku6, 4}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kperc, 0}, {kvib, 4}, {kdrive, 0}, {kclick, 15}, {krmix, 34}, {krsize, 65}, {kswell, 80}, {kvolume, 2.3f}}},
    {"Soap Opera", 17, {{ku1, 0}, {ku2, 0}, {ku3, 4}, {ku4, 8}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kperc, 0}, {kvib, 4}, {kvibdepth, 130}, {krotary, 0}, {kdrive, 0}, {kclick, 10}, {krmix, 26}, {kvolume, 0.6f}}},
    {"Low Lights", 16, {{ku1, 8}, {ku2, 8}, {ku3, 0}, {ku4, 0}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kperc, 0}, {kvib, 3}, {kdrive, 8}, {kclick, 20}, {krmix, 28}, {khorntone, 35}, {kvolume, -3.7f}}},
    {"Far Mics", 16, {{ku1, 6}, {ku2, 8}, {ku3, 8}, {ku4, 6}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kperc, 0}, {kmicdist, 90}, {kmicwidth, 100}, {krmix, 32}, {krsize, 70}, {kdrive, 15}, {kvolume, -6.9f}}},
    {"Just The Ping", 16, {{ku1, 0}, {ku2, 0}, {ku3, 0}, {ku4, 0}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kpercharm, 0}, {kpercdec, 0}, {kperclevel, 160}, {kvibup, 0}, {kdrive, 0}, {krmix, 24}, {kvolume, -5.1f}}},
    {"Chime Tabs", 16, {{ku1, 0}, {ku2, 0}, {ku3, 0}, {ku4, 0}, {ku5, 0}, {ku6, 8}, {ku7, 0}, {ku8, 8}, {ku9, 0}, {kpercharm, 1}, {kpercdec, 0}, {kvib, 1}, {kdrive, 5}, {krmix, 30}, {kwheeltone, 20}, {kvolume, -1.4f}}},
    {"Hard Bop", 16, {{ku1, 8}, {ku2, 8}, {ku3, 8}, {ku4, 4}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kpercharm, 1}, {kpercdec, 1}, {kpercvol, 0}, {kclick, 65}, {kdrive, 30}, {kvib, 5}, {kvolume, -7.5f}}},
    {"Bubble Shuffle", 18, {{ku1, 0}, {ku2, 0}, {ku3, 6}, {ku4, 6}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kperc, 0}, {kvibup, 0}, {kclick, 75}, {kdrive, 10}, {krmix, 12}, {kupperoct, 0}, {kspeed, 0}, {kslowrate, 1.1f}, {kvolume, 3}}},
    {"Skank Stab", 16, {{ku1, 8}, {ku2, 0}, {ku3, 8}, {ku4, 0}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 8}, {kperc, 0}, {kspeed, 2}, {kclick, 80}, {kdrive, 25}, {krmix, 20}, {kwheeltone, 15}, {kvolume, -8}}},
    {"Left Hand Bass", 24, {{ku1, 8}, {ku2, 8}, {ku3, 8}, {ku4, 0}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kl1, 8}, {kl2, 4}, {kl3, 8}, {kl4, 0}, {kl5, 0}, {kl6, 0}, {kl7, 0}, {kl8, 0}, {kl9, 0}, {kp1, 8}, {kp2, 4}, {kmanuals, 2}, {kpedsus, 30}, {kdrive, 28}, {kvolume, -7.5f}}},
    {"Walking Feet", 26, {{ku1, 8}, {ku2, 0}, {ku3, 8}, {ku4, 0}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 8}, {kl1, 0}, {kl2, 0}, {kl3, 6}, {kl4, 5}, {kl5, 0}, {kl6, 5}, {kl7, 0}, {kl8, 0}, {kl9, 0}, {kp1, 8}, {kp2, 6}, {kmanuals, 2}, {kpedsus, 55}, {kperc, 0}, {kdrive, 20}, {kviblo, 1}, {kvolume, -6.4f}}},
    {"Chorale Split", 30, {{ku1, 0}, {ku2, 0}, {ku3, 8}, {ku4, 6}, {ku5, 0}, {ku6, 0}, {ku7, 4}, {ku8, 0}, {ku9, 0}, {kl1, 0}, {kl2, 0}, {kl3, 6}, {kl4, 4}, {kl5, 0}, {kl6, 0}, {kl7, 0}, {kl8, 0}, {kl9, 0}, {kp1, 7}, {kp2, 3}, {kmanuals, 1}, {kperc, 0}, {kvib, 3}, {kviblo, 1}, {krotary, 0}, {krmix, 40}, {krsize, 75}, {kdrive, 0}, {kclick, 15}, {kvolume, -2.8f}}},
    {"Three Decks", 23, {{ku1, 8}, {ku2, 8}, {ku3, 8}, {ku4, 0}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kl1, 0}, {kl2, 0}, {kl3, 7}, {kl4, 5}, {kl5, 0}, {kl6, 0}, {kl7, 0}, {kl8, 0}, {kl9, 0}, {kp1, 8}, {kp2, 4}, {kmanuals, 3}, {kdrive, 25}, {kvolume, -6.2f}}},
    {"Motor Dive", 14, {{ku1, 8}, {ku2, 8}, {ku3, 8}, {ku4, 8}, {ku5, 0}, {ku6, 0}, {ku7, 0}, {ku8, 0}, {ku9, 0}, {kperc, 0}, {kbend, 12}, {kdrive, 45}, {kclick, 50}, {kvolume, -13.8f}}},
    {"Swell Wheel", 16, {{ku1, 8}, {ku2, 8}, {ku3, 6}, {ku4, 6}, {ku5, 0}, {ku6, 0}, {ku7, 4}, {ku8, 4}, {ku9, 0}, {kperc, 0}, {kwheel, 1}, {kpedal, 1}, {kdrive, 35}, {krmix, 25}, {kvib, 5}, {kvolume, -10.4f}}},
};
}
