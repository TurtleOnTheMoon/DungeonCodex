# Dungeon Codex
## Project Proposal & Design Document
**Version 3.1 | 2026-05-30**

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Target Hardware](#2-target-hardware)
3. [System Architecture](#3-system-architecture)
4. [Content Generation System](#4-content-generation-system)
5. [User Interface Design](#5-user-interface-design)
6. [Game Design](#6-game-design)
7. [Leaderboard System](#7-leaderboard-system)
8. [Multilanguage Support](#8-multilanguage-support)
9. [Save System](#9-save-system)
10. [Containerization](#10-containerization)
11. [Authentication System](#11-authentication-system)
12. [GitHub & Distribution](#12-github--distribution)
13. [Development Roadmap](#13-development-roadmap)
14. [Risk Register](#14-risk-register)
15. [Full Tech Stack](#15-full-tech-stack)

---

## 1. Executive Summary

**Dungeon Codex** is a D&D-themed roguelike text adventure built for jailbroken Kindle Touch devices running firmware 5.3.7.3. The game uses a fully touch-driven, context-sensitive button interface — buttons appear and change based on what the game currently needs from the player. No keyboard shortcuts, no memorization required.

The game runs in two modes:

- **Standalone mode** — fully offline, all content on-device, 30 pre-seeded dungeon configurations
- **Connected mode** — WiFi connection to a self-hosted Linux server delivering procedurally generated dungeons, richer narrative text, competitive leaderboard, and player authentication

Six language variants are supported: American English, British English, Mexican Spanish, Korean, Japanese, and Chinese (Simplified).

The server infrastructure runs entirely on self-hosted hardware with no external service dependencies. Content generation uses a local grammar engine for common events and a locally-run small language model (`phi3:mini` via Ollama) for rare story moments. The leaderboard is persisted on a QNAP NAS running MariaDB, backed by QNAP's RAID array and scheduled cloud backups.

---

## 2. Target Hardware

### 2.1 Kindle Touch

| Spec | Value |
|---|---|
| Model | Kindle Touch, 4th generation (2011) |
| Firmware | 5.3.7.3 (final official firmware for this device) |
| CPU | Freescale i.MX508 ARM Cortex-A8 @ 600 MHz |
| RAM | 256 MB (effective ~190–210 MB — Amazon `framework` process consumes ~50 MB in background) |
| Display | 6" e-ink, 800×600 px, 16-level grayscale |
| Input | Infrared touchscreen, Home button, Power button |
| Storage | ~4 GB internal (JFFS2 filesystem) |
| Connectivity | 802.11 b/g WiFi |
| OS | Amazon Linux (custom) |
| Homebrew entry | Jailbreak via NiLuJe's 5.x package + KUAL + MRPI |

The device has no physical keyboard. All interaction is touchscreen-driven, which makes the context-sensitive button UI a functional necessity rather than a stylistic choice.

**Key device paths (firmware 5.3.7.3):**

| Resource | Path |
|---|---|
| Framebuffer | `/dev/fb0` |
| E-ink driver | `mxcfb` (Freescale i.MX508) |
| Touch input | `/dev/input/event1` |
| App directory | `/mnt/us/extensions/dungeoncodex/` |
| Save files | `/mnt/us/dungeoncodex/saves/` |
| Font files | `/mnt/us/dungeoncodex/fonts/` |

**Jailbreak sequence for firmware 5.3.7.3:**

```
1. Download NiLuJe's jailbreak .bin for 5.3.x from MobileRead forums
2. Copy to Kindle root via USB
3. Settings → Update Your Kindle → jailbreak installs
4. Install KUAL via same update method
5. Install MRPI via KUAL
6. Install Dungeon Codex via MRPI package
```

### 2.2 Rocky Linux Server

| Spec | Value |
|---|---|
| OS | Rocky Linux (RHEL-compatible) |
| CPU | 4 cores |
| RAM | 8 GB |
| Container runtime | Podman (rootless, daemonless) |
| Orchestration | podman-compose |
| Role | Game API, grammar engine, local LLM, content cache |

### 2.3 QNAP NAS

| Spec | Value |
|---|---|
| Container runtime | Docker (via Container Station) |
| Storage | RAID-backed shared folders |
| Role | MariaDB leaderboard and auth database, scheduled backups |
| Backup tool | HBS 3 (Hybrid Backup Sync) |

---

## 3. System Architecture

### 3.1 Dual-Mode Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        STANDALONE MODE                          │
│                                                                 │
│  Kindle Touch                                                   │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  C app + Lua 5.1 scripting engine                         │ │
│  │  30 pre-seeded dungeon layouts (Lua tables)               │ │
│  │  Grammar engine subset (Lua-side, common events only)     │ │
│  │  All language packs + fonts on-device                     │ │
│  │  Save/load via JFFS2 filesystem                           │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                        CONNECTED MODE                           │
│                                                                 │
│  Kindle Touch ──── HTTP/JSON :8000 ────► Rocky Linux Server     │
│  ┌──────────────┐                       ┌─────────────────────┐ │
│  │ Display      │                       │ FastAPI             │ │
│  │ Touch input  │                       │ Grammar engine      │ │
│  │ UI state     │                       │ phi3:mini (Ollama)  │ │
│  │ Local saves  │                       │ SQLite cache        │ │
│  └──────────────┘                       └──────────┬──────────┘ │
│                                                    │             │
│                                          TCP :3306 │ (LAN only)  │
│                                                    ▼             │
│                                         QNAP NAS                │
│                                         ┌───────────────────┐   │
│                                         │ MariaDB 11        │   │
│                                         │ Auth + Leaderboard│   │
│                                         │ RAID storage      │   │
│                                         └───────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

On startup, the app checks for WiFi and an accessible server. If both are present, the player is offered a choice of mode. Save files are format-compatible between modes.

### 3.2 On-Device Stack

```
┌──────────────────────────────────────────┐
│      KUAL Launcher (MRPI installed)      │
└────────────────┬─────────────────────────┘
                 │ launches
┌────────────────▼─────────────────────────┐
│           Dungeon Codex (C99)            │
│  ┌─────────────────────────────────────┐ │
│  │  mxcfb framebuffer renderer         │ │  /dev/fb0
│  │  Infrared touch event parser        │ │  /dev/input/event1
│  │  Context-sensitive button engine    │ │
│  │  Lua 5.1 scripting bridge           │ │
│  │  Locale + font loader               │ │
│  │  libcurl HTTP client                │ │  connected mode only
│  │  JSON parser                        │ │  connected mode only
│  │  Save manager (JSON / JFFS2)        │ │
│  └─────────────────────────────────────┘ │
└──────────────────────────────────────────┘
```

**Why C + Lua:** C handles all system-level work — framebuffer writes, input parsing, networking — with minimal memory overhead. Lua 5.1 (~200 KB resident) provides a hot-swappable scripting layer for all game rules, content, and locale strings. Updating game content or fixing balance never requires recompiling the C binary.

### 3.3 Server Stack (Rocky Linux)

```
┌──────────────────────────────────────────────────────────────────┐
│                     Rocky Linux (podman-compose)                 │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                    Internal Network                       │   │
│  │                                                           │   │
│  │  ┌──────────────────────┐   ┌──────────────────────────┐ │   │
│  │  │  dungeoncodex-api    │──►│  dungeoncodex-ollama     │ │   │
│  │  │  FastAPI :8000       │   │  phi3:mini via Ollama    │ │   │
│  │  └──────────┬───────────┘   └──────────┬───────────────┘ │   │
│  └─────────────┼──────────────────────────┼─────────────────┘   │
│                │                          │                      │
│          [cache_data]             [ollama_models]                │
│          SQLite (local vol)       phi3:mini weights              │
│          content cache only       (~2.3 GB, persists)            │
│                │                                                 │
│                └──── TCP :3306 (LAN) ───► QNAP MariaDB           │
└──────────────────────────────────────────────────────────────────┘
```

### 3.4 Database Architecture

Data is split by persistence requirement and failure tolerance:

| Data | Engine | Host | Survives NAS outage? |
|---|---|---|---|
| Users and sessions | MariaDB 11 | QNAP NAS | Login fails gracefully; existing on-device tokens still valid until expiry |
| Leaderboard scores | MariaDB 11 | QNAP NAS | Graceful degradation — game fully playable |
| Content cache (phi3:mini output) | SQLite | Rocky Linux local volume | Yes — regenerable |
| Ollama model weights | Named volume | Rocky Linux | Yes — local |
| Save files + session token | JSON on JFFS2 | Kindle device | Yes — on-device |

If the QNAP NAS is unreachable, the game runs normally in all other respects. Auth and leaderboard API endpoints return `{"available": false}` with a localised message — no crash, no data loss.

---

## 4. Content Generation System

### 4.1 Design Principle

Running a local LLM for every game event on a 4-core CPU server produces noticeable latency even in a turn-based game. The solution is a two-tier generator where the fast path (grammar engine) handles the vast majority of events and the slow path (phi3:mini) fires only for rare story moments where a brief pause is dramatically appropriate.

### 4.2 Priority Chain

```
Content request arrives
        │
        ▼
SQLite cache hit? ─── yes ──► return immediately (< 1ms)
        │ no
        ▼
Common event? ────── yes ──► grammar engine (instant, no cache)
        │ no
        ▼
Special event ───────────────► phi3:mini via Ollama (3–5s on 4 cores)
                                └─► write result to SQLite cache
                                └─► return to client
```

### 4.3 Event Classification

| Content Type | Generator | Frequency | Cached |
|---|---|---|---|
| Room entry description | Grammar | Every room | No |
| Combat hit / miss narration | Grammar | Every turn | No |
| Item pickup / identification | Grammar | Every loot | No |
| Enemy behavior text | Grammar | Every turn | No |
| Merchant dialogue | Grammar | Common | No |
| Floor transition flavour | Grammar | Per floor | No |
| Boss room introduction | phi3:mini | Once per boss type | Yes, forever |
| Unique NPC conversation | phi3:mini | Rare | Yes, forever |
| Quest-giving dialogue | phi3:mini | Rare | Yes, forever |
| Dungeon lore inscriptions | phi3:mini | Per dungeon seed | Yes, forever |
| Character death epitaph | phi3:mini | Per run | Yes, per run |

### 4.4 Grammar Engine

A context-free grammar system (Tracery-style) written in Python. Rules are defined natively per locale — not translated — so grammar is always correct in the target language. Generation is seeded from the dungeon's RNG, so the same room always produces the same description. Saves and replays are fully consistent.

```python
# Example: en_US room grammar
grammar = {
    "room": ["#mood# #space#. #detail#"],
    "mood": ["Damp and cold,", "Dimly lit,", "Reeking of rot,", "Eerily silent,"],
    "space": [
        "a low stone chamber lined with #wall#",
        "a vaulted hall with #ceiling# overhead",
    ],
    "wall":    ["rusted sconces", "faded battle murals", "iron chains"],
    "ceiling": ["crumbling arches", "hanging stalactites"],
    "detail":  ["#enemy_present#", "Silence presses in.", "#atmosphere#"],
    "enemy_present": ["A #enemy# lurks near the far wall.", "Two #enemy#s block the exit."],
    "enemy":   ["skeleton", "goblin", "giant rat", "dark cultist"],
    "atmosphere": ["Somewhere, water drips.", "The air smells of sulfur."],
}
```

### 4.5 Local Model (phi3:mini)

| Property | Value |
|---|---|
| Model | phi3:mini (3.8B parameters) |
| Quantization | Q4_K_M |
| Runtime | Ollama |
| RAM usage | ~2.3 GB |
| Inference speed | 8–12 tokens/s (4 CPU cores) |
| Generation time | ~3–5 seconds for a 40-token description |
| Languages | English and Spanish only |

**CJK language handling:** phi3:mini output quality for Korean, Japanese, and Chinese at 3.8B parameters is inconsistent. For these three locales, special events use an **enriched grammar ruleset** with deeper rule trees and more variety rather than the local model.

```python
def get_generator(event_type: str, locale: str):
    CJK = {"ko_KR", "ja_JP", "zh_CN"}
    if event_type == "common":
        return grammar_engine
    if event_type == "special" and locale in CJK:
        return enriched_grammar_engine   # richer rules, not local model
    return local_model                   # phi3:mini for en_US, en_GB, es_MX
```

### 4.6 Server RAM Budget

| Component | RAM |
|---|---|
| OS + overhead | ~500 MB |
| FastAPI server | ~150 MB |
| Grammar engine (Python) | ~30 MB |
| phi3:mini Q4 via Ollama | ~2.3 GB |
| SQLite cache | ~50 MB |
| **Total** | **~3.0 GB** (5 GB headroom) |

---

## 5. User Interface Design

### 5.1 Context-Sensitive Button System

There are no persistent keyboard shortcuts. The button area renders only the actions valid for the current game state. When context changes, the button area performs a full e-ink refresh and redraws with the new button set. Players never need to memorize controls.

**Touch target sizing:** Minimum 90px tall per button. The Kindle Touch uses an infrared grid (not capacitive), which is less precise than a smartphone screen — oversized targets are essential for reliable tap detection.

**Button data structure (Lua):**

```lua
contexts["combat"] = {
    { label = "ATTACK",     action = "combat.attack"        },
    { label = "DEFEND",     action = "combat.defend"        },
    { label = "CAST SPELL", action = "combat.spell_menu"    },
    { label = "USE ITEM",   action = "inventory.use_combat" },
    { label = "FLEE",       action = "combat.flee"          },
}

contexts["movement"] = {
    { label = "NORTH", action = "move.north"     },
    { label = "SOUTH", action = "move.south"     },
    { label = "EAST",  action = "move.east"      },
    { label = "WEST",  action = "move.west"      },
    { label = "BACK",  action = "ctx.exploration"},
}
```

### 5.2 Context Map

```
[main_menu]
  ├── New Game ──► [char_race] ──► [char_class] ──► [char_stats] ──► [exploration]
  ├── Load Game ──────────────────────────────────────────────────► [exploration]
  ├── Leaderboard ──► [leaderboard]
  └── Settings ──► [settings]  (language, difficulty, server URL)

[exploration]
  ├── Move ──► [movement] ──► room transition ──► [exploration]
  │                               └── enemy detected ──► [combat]
  ├── Look ──► (text update, stay in exploration)
  ├── Inventory ──► [inventory] ──► [item_action]
  └── Rest ──► (text update, stay in exploration)

[combat]
  ├── Attack ──► resolve turn ──► stay or [exploration] on victory/death
  ├── Defend ──► resolve turn
  ├── Cast Spell ──► [spell_select] ──► cast ──► resolve turn
  ├── Use Item ──► [inventory_combat] ──► resolve turn
  └── Flee ──► attempt escape ──► [exploration] or stay

[inventory] / [inventory_combat]
  └── item list (scrollable)
      └── select item ──► [item_action]
          ├── Equip / Use / Drop / Examine
          └── Back

[level_up]
  └── choose stat or feature ──► confirm ──► [exploration]

[text_input]
  └── on-screen keyboard for User ID and Access Code entry (first launch only)

[leaderboard]
  ├── Top Scores (global)
  ├── My Scores (device history)
  ├── By Class
  └── Back ──► [main_menu]

[death_summary]
  ├── Submit Score ──► POST leaderboard ──► [leaderboard]
  ├── View Scores ──► [leaderboard]
  └── Main Menu ──► [main_menu]
```

### 5.3 Screen Layout (800×600)

```
┌────────────────────────────────────────────────┐  y=0
│  Floor 3  │  Aldric the Fighter  │  HP: 24/32  │  48px — static header, no refresh
├────────────────────────────────────────────────┤  y=48
│                                                │
│  You enter a damp stone chamber. Rusted        │
│  sconces cling to the walls, long unlit.       │
│  The smell of rot hangs in the air.            │
│                                                │  text area
│  Two skeletons turn toward you, their          │  partial refresh per turn
│  eye sockets glowing with pale blue flame.     │
│                                                │
│  The skeletons advance.                        │
│                                                │
├────────────────────────────────────────────────┤  y=460
│  ┌─────────────────┐  ┌─────────────────┐      │
│  │     ATTACK      │  │     DEFEND      │      │  90px buttons
│  └─────────────────┘  └─────────────────┘      │
│  ┌─────────────────┐  ┌─────────────────┐      │
│  │   CAST SPELL    │  │      FLEE       │      │  90px buttons
│  └─────────────────┘  └─────────────────┘      │
└────────────────────────────────────────────────┘  y=640
```

### 5.4 On-Screen Keyboard (text_input context)

Used once at first launch for User ID and Access Code entry. Excludes visually ambiguous characters (`0`, `O`, `1`, `I`, `L`, `8`, `9`).

```
┌────────────────────────────────────────────────┐
│  Enter Access Code                             │
│  ┌──────────────────────────────────────────┐  │
│  │  K  7  X  9  -  _  _  _  _             │  │
│  └──────────────────────────────────────────┘  │
│                                                │
│  [ A ][ B ][ C ][ D ][ E ][ F ][ G ][ H ]     │
│  [ J ][ K ][ M ][ N ][ P ][ Q ][ R ][ S ]     │
│  [ T ][ U ][ V ][ W ][ X ][ Y ][ Z ][ - ]     │
│  [ 2 ][ 3 ][ 4 ][ 5 ][ 6 ][ 7 ]               │
│                                                │
│  [ BACKSPACE ]              [ CONFIRM ]        │
└────────────────────────────────────────────────┘
```

### 5.5 E-Ink Refresh Strategy

| Trigger | Refresh Type | Rationale |
|---|---|---|
| Text output update (same context) | Partial (~200ms) | Keeps reading flow smooth |
| Context change (button set changes) | Full (~500ms) | Eliminates ghost outlines from old buttons |
| Button tap confirmation | Invert flash on tapped button only | Confirms tap registered |
| Screen idle > 2 minutes | Full | Clears accumulated ghosting |

---

## 6. Game Design

### 6.1 Roguelike Core

| Feature | Standalone | Connected |
|---|---|---|
| Permadeath | Yes | Yes |
| Procedural dungeons | 30 pre-seeded layouts | Fully dynamic BSP generation |
| Turn-based combat | Yes | Yes |
| Fog of war (text-described) | Yes | Yes |
| Random loot | Fixed tables | Weighted contextual tables |
| Room narration | Lua grammar subset | Full Python grammar engine |
| Special event narration | Scripted lines | phi3:mini (cached) |
| Dungeon depth | 10 floors | Unlimited |
| Daily challenge seed | No | Server-issued daily seed |
| Leaderboard | No | Yes (MariaDB on QNAP) |

### 6.2 D&D Mechanics

**Character creation:**

| Choice | Options |
|---|---|
| Race | Human, Elf, Dwarf, Halfling, Tiefling, Dragonborn |
| Class | Fighter, Wizard, Rogue, Cleric, Ranger, Bard |
| Stats | STR, DEX, CON, INT, WIS, CHA — point-buy default, 4d6 drop-lowest optional |

Each race has a passive stat bonus and one racial trait. Each class has a unique core mechanic: Fighter gets Action Surge, Wizard gets Arcane Recovery, Rogue gets Sneak Attack, Cleric gets Channel Divinity, Ranger gets Favored Enemy, Bard gets Bardic Inspiration.

**Combat system:**
- Initiative order (d20 + DEX modifier)
- Action economy: one action + one bonus action per turn
- Attack rolls: d20 + proficiency bonus + stat modifier vs. target AC
- Damage rolls: weapon die + modifier
- Saving throws: d20 + modifier vs. effect DC
- Conditions: poisoned, stunned, frightened, restrained, blinded — all expressed in text
- Death saves: three failures = permanent death (roguelike)

**Spellcasting:**
- Spell slots per PHB table, per class and level
- Prepared spell list chosen at rest
- Cantrips unlimited use
- Upcasting supported (higher slot = stronger effect)

**Progression:**
- XP from combat, exploration, and quest completion
- Levels 1–10 (appropriate roguelike scope)
- Level-up triggers `[level_up]` context with touch-driven stat and feature choices

**Economy:**
- Gold from loot and merchants
- `[shop]` context: scrollable item list with Buy / Sell / Examine / Leave buttons
- Consumables (potions, scrolls), equipment (weapons, armor, accessories)
- Encumbrance-aware inventory

**Monsters:**
- D&D 5e-inspired stat blocks: HP, AC, attack bonus, damage, special abilities, CR
- Encounter tables per floor with CR scaling
- Elite variants at floor 5, boss encounter at floor 10

---

## 7. Leaderboard System

### 7.1 Design

Server-side only (not available in standalone mode). Scores are submitted automatically at run-end — on death or floor 10 completion. Submission is opt-in per run; the player can skip from the `[death_summary]` screen.

**Score formula:**

```
score = (floor_reached    × 1,000)
      + (enemies_killed   × 25)
      + (boss_kills       × 500)
      + (gold_collected   × 1)
      + (turns_survived   × 2)
      × class_multiplier          (Wizard 1.10×, Rogue 1.05×, others 1.00×)
```

### 7.2 MariaDB Schema

```sql
CREATE TABLE leaderboard (
    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id         VARCHAR(16)  NOT NULL,
    player_name     VARCHAR(64)  NOT NULL,
    locale          VARCHAR(10)  NOT NULL,
    race            VARCHAR(32)  NOT NULL,
    class           VARCHAR(32)  NOT NULL,
    score           INT          NOT NULL,
    floor_reached   TINYINT      NOT NULL,
    enemies_killed  INT          NOT NULL,
    boss_kills      TINYINT      NOT NULL,
    gold_collected  INT          NOT NULL,
    turns_survived  INT          NOT NULL,
    death_cause     VARCHAR(128),
    run_duration_s  INT          NOT NULL,
    submitted_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_score  (score DESC),
    INDEX idx_user   (user_id),
    INDEX idx_class  (class),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
) ENGINE=InnoDB;
```

### 7.3 API Endpoints

| Method | Endpoint | Auth Required | Description |
|---|---|---|---|
| `POST` | `/leaderboard/submit` | Session token | Submit a completed run |
| `GET` | `/leaderboard/top?limit=20` | Session token | Global top scores |
| `GET` | `/leaderboard/top?class=wizard` | Session token | Filter by class |
| `GET` | `/leaderboard/player/{user_id}` | Session token | Player run history |
| `GET` | `/leaderboard/player/{user_id}/best` | Session token | Player personal best |

### 7.4 Graceful Degradation

If the QNAP NAS is offline, all leaderboard endpoints return `{"available": false}` with a localised "temporarily unavailable" message. The game continues normally — leaderboard is the only affected feature.

### 7.5 On-Device Display

```
  RANK  PLAYER         CLASS      FLOOR   SCORE
  ──────────────────────────────────────────────
   #1   Aldric         Fighter      10   42,800
   #2   Yuna           Wizard        8   38,200
   #3   Kang-min       Rogue         7   31,500
  ──────────────────────────────────────────────
  Your best:  Floor 6  /  24,100  (Cleric, en_US)
```

Leaderboard data is fetched on context entry and locally cached for 5 minutes.

---

## 8. Multilanguage Support

### 8.1 Locale Overview

| Locale | Language | Script | Font |
|---|---|---|---|
| `en_US` | American English | Latin | Built-in Kindle font |
| `en_GB` | British English | Latin | Built-in Kindle font |
| `es_MX` | Mexican Spanish | Latin + diacritics | Extended Latin bitmap (~300 KB) |
| `ko_KR` | Korean | Hangul | Nanum Gothic subset (~3 MB) |
| `ja_JP` | Japanese | Hiragana + Katakana + Kanji | M+ font subset (~5 MB) |
| `zh_CN` | Chinese Simplified | Hanzi | WenQuanYi subset (~8 MB) |

### 8.2 String Table System

All in-game text lives in Lua locale files. Only the active locale is loaded into RAM at any time.

```
kindle/content/strings/
  en_US.lua
  en_GB.lua
  es_MX.lua
  ko_KR.lua
  ja_JP.lua
  zh_CN.lua

server/grammar/
  en_US.py        ← standard rule depth
  en_GB.py
  es_MX.py
  ko_KR.py        ← enriched rule depth (no local model for CJK)
  ja_JP.py
  zh_CN.py
```

### 8.3 Font Loading

CJK fonts are distributed as optional MRPI packages (~3–8 MB each), installed separately from the base game. On startup, if the active locale requires a font that is not present on-device, the app prompts the player to install it via WiFi or switch to a Latin locale.

Only one font file is resident in RAM at a time.

**On-device RAM budget per active locale:**

| Active locale | Font RAM | Game + engine RAM | Remaining |
|---|---|---|---|
| en_US / en_GB | ~50 KB | ~80 MB | ~120 MB |
| es_MX | ~300 KB | ~80 MB | ~120 MB |
| ko_KR | ~3 MB | ~80 MB | ~117 MB |
| ja_JP | ~5 MB | ~80 MB | ~115 MB |
| zh_CN | ~8 MB | ~80 MB | ~112 MB |

---

## 9. Save System

Saves are JSON files on the Kindle's JFFS2 filesystem. One active save per run (roguelike convention — no save-scumming). Autosave triggers after every room transition and combat resolution.

```json
{
  "version": 1,
  "locale": "ko_KR",
  "mode": "connected",
  "server_url": "http://192.168.1.x:8000",
  "auth": {
    "user_id": "aldric",
    "display_name": "Aldric",
    "session_token": "550e8400-e29b-41d4-a716-446655440000",
    "expires_at": "2027-05-30T00:00:00Z"
  },
  "character": {
    "name": "Aldric",
    "race": "human",
    "class": "fighter",
    "level": 3,
    "stats": { "str": 16, "dex": 12, "con": 14, "int": 10, "wis": 11, "cha": 13 },
    "hp": 24,
    "hp_max": 32,
    "xp": 450,
    "spell_slots": {},
    "inventory": []
  },
  "dungeon": {
    "seed": 7281,
    "floor": 3,
    "room_id": 12,
    "visited_rooms": [1, 2, 4, 7, 11, 12]
  },
  "run_start": "2026-05-30T14:22:00Z"
}
```

Save format is identical between standalone and connected mode. Switching modes mid-run is supported.

---

## 10. Containerization

### 10.1 Rocky Linux — podman-compose

**Project layout:**

```
dungeoncodex/
├── docker-compose.yml           ← Rocky Linux: api + ollama + mariadb-dev profile
├── docker-compose.nas.yml       ← QNAP NAS: MariaDB only
├── .env                         ← gitignored secrets
├── .env.example                 ← committed placeholder
├── database/init/01_schema.sql  ← MariaDB init SQL
├── server/                      ← FastAPI application
└── scripts/                     ← Deployment helpers
```

**Services:**

| Service | Image | Host | Port |
|---|---|---|---|
| `dungeoncodex-api` | Custom (Python 3.11-slim) | Rocky Linux | 8000 (external) |
| `dungeoncodex-ollama` | `ollama/ollama:latest` | Rocky Linux | internal only |
| `dungeoncodex-mariadb-dev` | `mariadb:11` | Rocky Linux (dev profile only) | 3306 |
| `dungeoncodex-mariadb` | `mariadb:11` | QNAP NAS | 3306 (LAN only) |

**Volume strategy:**

| Volume | Data | Host | Lost on rebuild? |
|---|---|---|---|
| `dungeoncodex_cache` | SQLite content cache | Rocky Linux | No |
| `dungeoncodex_ollama_models` | phi3:mini weights (~2.3 GB) | Rocky Linux | No |
| `/share/dungeoncodex/mysql` | MariaDB data | QNAP RAID | No |

### 10.2 Deployment Commands

```bash
# First-time setup (Rocky Linux)
dnf install -y podman podman-compose
git clone https://github.com/youruser/dungeoncodex /opt/dungeoncodex
cd /opt/dungeoncodex
cp .env.example .env && vi .env
bash scripts/init_model.sh    # pulls phi3:mini (once only)

# Routine operations
podman-compose up -d           # start
podman-compose down            # stop (volumes preserved)
podman-compose up -d --build   # rebuild after code changes
podman-compose logs -f api     # tail logs

# Local dev/testing (includes MariaDB locally)
podman-compose --profile dev up -d
```

### 10.3 Rocky Linux SELinux Notes

Named volumes work with SELinux without extra labels. For bind mounts, append `:Z`:

```yaml
volumes:
  - ./config/file.toml:/app/config.toml:ro,Z
```

Open API port and configure firewalld:

```bash
firewall-cmd --permanent --add-port=8000/tcp
firewall-cmd --reload
semanage port -a -t http_port_t -p tcp 8000
```

### 10.4 Backup

**SQLite cache (Rocky Linux) — daily cron:**

```bash
# Runs via: 0 3 * * * /opt/dungeoncodex/scripts/backup_cache.sh
podman exec dungeoncodex-api python -c "
import sqlite3, os
src = sqlite3.connect(os.getenv('CACHE_DB_PATH', '/cache/cache.db'))
dst = sqlite3.connect('/cache/cache_backup_tmp.db')
src.backup(dst); dst.close(); src.close()
"
podman cp dungeoncodex-api:/cache/cache_backup_tmp.db \
    /opt/dungeoncodex/backups/cache_$(date +%Y%m%d).db
```

**MariaDB (QNAP) — daily via QNAP Task Scheduler:**

```bash
docker exec dungeoncodex-mariadb \
  sh -c 'mysqldump -u"$MARIADB_USER" -p"$MARIADB_PASSWORD" dungeoncodex \
  > /var/lib/mysql/backup_$(date +%Y%m%d).sql'
```

HBS 3 then backs up `/share/dungeoncodex/` to the configured cloud or external destination.

---

## 11. Authentication System

### 11.1 Design Rationale

The server is private and invite-only. Authentication ensures that only admin-approved players can access the game API, submit scores, and appear on the leaderboard. Each player is issued a unique User ID and Access Code by the admin. After a successful first login the server issues a long-lived session token stored on the Kindle — the player never enters credentials again unless their session is revoked.

### 11.2 Credential Format

| Field | Format | Example |
|---|---|---|
| User ID | Admin-chosen, alphanumeric + underscore, max 16 chars | `aldric`, `kang_min` |
| Access Code | System-generated, 8 chars, two groups of 4 with dash | `K7X9-MP4R` |
| Session Token | UUID v4, returned after login, stored on Kindle | `550e8400-...` |

Access codes exclude visually ambiguous characters (`0`, `O`, `1`, `I`, `L`, `8`, `9`) to reduce input errors on the touch keyboard.

### 11.3 Authentication Flow

```
ADMIN                        SERVER                       PLAYER (Kindle)
  │                              │                              │
  ├─ POST /admin/users/create ──►│                              │
  │  (X-Admin-Key header)        │ generate access_code         │
  │                              │ store bcrypt hash            │
  │◄── { user_id, access_code } ─┤ (plaintext shown once only)  │
  │                              │                              │
  │── share out-of-band ─────────┼─────────────────────────────►│
  │                              │                              │
  │                              │◄── POST /auth/login ─────────┤ first launch
  │                              │    { user_id, access_code }  │
  │                              ├── validate bcrypt hash        │
  │                              ├── { session_token } ─────────►│
  │                              │                              │ stored in save config
  │                              │                              │
  │                              │◄── GET /leaderboard/top ─────┤ every request
  │                              │    Authorization: Bearer ... │
```

### 11.4 MariaDB Schema

```sql
CREATE TABLE users (
    user_id          VARCHAR(16)  PRIMARY KEY,
    access_code_hash VARCHAR(255) NOT NULL,        -- bcrypt, never plaintext
    display_name     VARCHAR(64)  NOT NULL,
    created_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at     DATETIME,
    is_active        BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE sessions (
    token        VARCHAR(64)  PRIMARY KEY,          -- UUID v4
    user_id      VARCHAR(16)  NOT NULL,
    created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at   DATETIME     NOT NULL,
    INDEX idx_user (user_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);
```

### 11.5 API Endpoints

**Admin endpoints** — require `X-Admin-Key` header:

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/admin/users/create` | Create user → returns `{user_id, access_code}` once |
| `GET` | `/admin/users` | List all users and active status |
| `PATCH` | `/admin/users/{user_id}/deactivate` | Revoke a player's access |
| `DELETE` | `/admin/users/{user_id}/sessions` | Invalidate all sessions for a user |

**Auth endpoints:**

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/login` | Validate credentials → return session token |
| `POST` | `/auth/logout` | Invalidate current session token |

Sessions are long-lived (365 days) — players authenticate once per device. All other game endpoints require `Authorization: Bearer {session_token}`.

### 11.6 Admin Convenience Script

```bash
# Create a player account and print credentials
ADMIN_KEY=yourkey bash scripts/create_user.sh aldric "Aldric the Fighter"

# Output:
# === USER CREATED ===
# User ID     : aldric
# Access Code : K7X9-MP4R
# Note        : Share these with the player. The access code cannot be retrieved again.
# ====================
```

---

## 12. GitHub & Distribution

- **Repository:** Public on GitHub, MIT licence
- **Running instance:** Private, not internet-exposed — invited players receive the server LAN address manually
- **Server address:** Configured once on the Kindle at first launch, stored in the save config. Anyone can point the game at their own self-hosted instance.
- **Secrets:** All credentials in `.env` (gitignored). `.env.example` committed with placeholder values.
- **CJK font packs:** Distributed as separate MRPI `.bin` packages (too large for the base repo). Linked from the README.

**`.gitignore` key entries:**

```
.env
*.db
*.db-shm
*.db-wal
kindle/fonts/cjk/
backups/
```

---

## 13. Development Roadmap

### Phase 1 — Device Foundation (6–8 weeks)
- [ ] Jailbreak Kindle Touch 5.3.7.3 via NiLuJe's package; install KUAL + MRPI
- [ ] Set up ARM cross-compilation toolchain on development machine
- [ ] mxcfb framebuffer renderer in C (Latin charset, bitmap font)
- [ ] Infrared touch event parser and button hit-detection loop (`/dev/input/event1`)
- [ ] Context engine — Lua 5.1 bridge, context switching, button layout renderer
- [ ] E-ink refresh strategy implementation (partial vs. full, ghosting handling)
- [ ] Locale loader and Lua string table system
- [ ] Save/load system (JSON serialisation on JFFS2)
- [ ] **Milestone:** Title screen, language select, one navigable room on device

### Phase 2 — Core Game Loop (8–10 weeks)
- [ ] D&D character creation flow (race → class → stats, fully touch-driven)
- [ ] Turn-based combat engine in Lua (initiative, attack rolls, saving throws, conditions)
- [ ] Standalone dungeon system — 30 pre-seeded BSP layouts as Lua tables
- [ ] Inventory, equipment slots, encumbrance
- [ ] Loot tables and item system (weapons, armour, consumables, scrolls)
- [ ] 10 floors with CR-scaled encounter tables and floor 5/10 bosses
- [ ] Level-up flow (context-driven stat and feature choices)
- [ ] Shop context (merchant NPC, buy/sell)
- [ ] **Milestone:** Full standalone run playable in English from character creation to death or floor 10

### Phase 3 — Language Support (4–6 weeks)
- [ ] CJK glyph renderer (bitmap lookup table, single-locale-in-RAM constraint)
- [ ] Extended Latin renderer (diacritics for es_MX)
- [ ] String tables for all 6 locales
- [ ] Grammar rule files for all 6 locales (Lua subset for standalone)
- [ ] Language selection menu and mid-game language switching
- [ ] MRPI font pack builds for ko_KR, ja_JP, zh_CN
- [ ] **Milestone:** Full standalone run playable in all 6 locales

### Phase 4 — Server & Connected Mode (6–8 weeks)
- [ ] Rocky Linux server setup — Podman, podman-compose, firewalld, SELinux policy
- [ ] QNAP MariaDB container — deploy via Container Station, verify RAID persistence
- [ ] User creation and auth flow end-to-end test
- [ ] BSP procedural dungeon generator (server-side)
- [ ] Python grammar engine (all 6 locale rule files, enriched CJK rulesets)
- [ ] Ollama setup + phi3:mini integration + local SQLite cache layer
- [ ] Leaderboard API full implementation and graceful degradation
- [ ] WiFi client on Kindle (libcurl, JSON parser, server URL config screen)
- [ ] `[text_input]` on-screen keyboard for credential entry
- [ ] First-launch auth flow on Kindle
- [ ] Connected mode game loop (request/response per turn, next-room prefetch)
- [ ] `[leaderboard]` and `[death_summary]` contexts on Kindle
- [ ] Daily challenge seed (server-issued)
- [ ] **Milestone:** Full connected run with procedural dungeons, phi3:mini narrative, auth, and leaderboard

### Phase 5 — Polish & Release (3–4 weeks)
- [ ] Difficulty settings: Casual / Standard / Hardcore / Roguelike (permadeath + no hints)
- [ ] Run history persistence (last 10 runs, personal best, stored on-device)
- [ ] Backup scripts and cron jobs (SQLite cache + MariaDB)
- [ ] MRPI base game package build and installer
- [ ] GitHub README — device requirements, jailbreak link, server setup guide, QNAP setup, CJK font install, custom server configuration
- [ ] Playtesting across all 6 locales, both modes, all difficulty settings
- [ ] **Milestone:** Public GitHub release

**Total estimated timeline: 6–7 months**

---

## 14. Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Amazon framework RAM usage varies by firmware sub-version | Medium | Medium | Profile on device in Phase 1; tune font subset sizes if headroom is tighter than expected |
| mxcfb ioctl interface differs from documented spec on 5.3.7.3 | Low | High | Test full/partial refresh in Phase 1 before building on top of it |
| Infrared touch grid imprecision causes mis-taps | Medium | Medium | 90px minimum button height; tap-confirmation flash; undo-last-action option |
| CJK fonts exceed practical RAM budget under combined load | Medium | Medium | Page-swap glyph blocks; only load glyphs for characters currently on screen |
| phi3:mini CJK output quality too low for use | High | Low | Already mitigated — CJK locales use enriched grammar only; no model dependency |
| Amazon OTA update breaks jailbreak on 5.3.7.3 | Low | High | Disable OTA updates via jailbreak; document firmware rollback procedure |
| QNAP NAS offline breaks auth and leaderboard | Medium | Low | Graceful degradation designed; game fully playable without NAS |
| WiFi latency in connected mode feels sluggish | Low | Medium | Prefetch next room content after current turn resolves |
| Lua GC pauses cause visible rendering stutter | Low | Low | Manually tune GC step size; cap live object count per turn cycle |
| Access code brute-forced on private server | Low | Low | bcrypt hashing; admin can revoke sessions instantly; server is LAN-only |

---

## 15. Full Tech Stack

| Component | Technology | Host |
|---|---|---|
| Native game app | C99 | Kindle Touch |
| Game scripting & logic | Lua 5.1 | Kindle Touch |
| HTTP client | libcurl | Kindle Touch |
| E-ink renderer | mxcfb ioctl + custom bitmap renderer | Kindle Touch |
| Latin bitmap font | Custom compiled bitmap | Kindle Touch |
| CJK fonts | Nanum Gothic / M+ / WenQuanYi (subsets, MRPI packages) | Kindle Touch |
| Save format | JSON (JFFS2 filesystem) | Kindle Touch |
| Game API | Python 3.11 + FastAPI | Rocky Linux |
| Grammar engine | Python (custom Tracery-style, per locale) | Rocky Linux |
| Local LLM runtime | Ollama | Rocky Linux |
| Local LLM model | phi3:mini (Q4_K_M, ~2.3 GB RAM) | Rocky Linux |
| Content cache | SQLite via aiosqlite | Rocky Linux (local volume) |
| Password hashing | bcrypt | Rocky Linux |
| MariaDB driver | aiomysql + SQLAlchemy 2.x async | Rocky Linux |
| Retry logic | tenacity | Rocky Linux |
| Container runtime | Podman (rootless) | Rocky Linux |
| Orchestration | podman-compose | Rocky Linux |
| Leaderboard + auth database | MariaDB 11 | QNAP NAS |
| NAS container runtime | Docker (Container Station) | QNAP NAS |
| NAS data storage | RAID-backed QNAP shared folder | QNAP NAS |
| NAS backup | HBS 3 + mysqldump cron | QNAP NAS |
| Model weights storage | Named Podman volume | Rocky Linux |
| Source control | Git / GitHub (public, MIT licence) | GitHub |
| Secrets management | `.env` file (gitignored) | Rocky Linux / QNAP |
