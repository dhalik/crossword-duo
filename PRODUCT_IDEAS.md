# Crossword Duo — Product Strategy & Ideas Roadmap

## 1. Overview & Core Concept
**Crossword Duo** is a frictionless, peer-to-peer (P2P) cooperative crossword game designed for couples, friends, and families. 
Instead of a single player monopolizing all the easy clues, the puzzle is split asymmetrically:
* **Player A (Host):** Gets Across clues.
* **Player B (Guest):** Gets Down clues.
* **The Synergy:** Every completed word provides intersecting letters (crosses) that unlock words the other player is stuck on.
* **Swap Mechanism:** A "Swap Clues" feature lets partners trade clue sets mid-game or after a first pass to review and cross-check.

---

## 2. Guiding Philosophy: Zero Friction
* **No Accounts / Logins Required:** Anyone can host or join via a short 4-letter room code in under 5 seconds.
* **Serverless P2P Networking:** Direct WebRTC DataChannels between phones—no heavy persistent servers or hosting costs.
* **PWA & Native App Format:** Installs seamlessly to home screens via browser or packages directly into Google Play (TWA) and Apple App Store.
* **Clean Mobile UX:** Pinned in-app keyboard eliminates OS keyboard viewport jumping/scrolling; auto-skipping skips already filled letters; auto-advances to the next word upon completion.

---

## 3. Product & Feature Ideas

### Gameplay & Mechanics
* **Fog of War:** Partner's uncrossed clue numbers remain hidden on your grid until an intersecting letter is unlocked.
* **Request a Cross (Nudge):** If a player is stuck on a clue, tap a "Ping" button that highlights the intersecting word on their partner’s screen with a gentle nudge.
* **Clue Handoff Tokens:** A limited number of trades per game where a clue outside a player's domain (e.g. pop culture vs. classical music) can be passed to their partner's tray.
* **Wordle-Style Shareable Scorecard:**
  ```text
  🧩 Crossword Duo #14
  ⏱️ 3m 12s | 1 Clue Swap
  Partner A (Across) 🤝 Partner B (Down)
  playcrosswordduo.com
  ```

### Content & Puzzle Pipeline
* **Daily 5×5 Mini (Automated Pipeline):**
  * Automated constraint-satisfaction grid generation + LLM clue generation (via GitHub Actions cron).
  * 100% royalty-free, published automatically every midnight.
* **Curated 15×15 Standard Crosswords:**
  * Sourced from open-source libraries (.puz format) and partnerships with indie constructors.
* **Custom Date Night / Anniversary Crosswords:**
  * Tool for users to input personal inside jokes, names, and memories to generate a private couple crossword.

---

## 4. Growth & Analytics (Pre-Monetization Phase)

### Zero-Friction Analytics (PostHog / Umami)
* **Key Metrics to Track:**
  * Daily Active Players (DAU) & 7-day retention.
  * Room creation vs. guest join conversion rate (P2P connection reliability).
  * Completion rate, average solve times, and Swap button usage.

### 1-Tap Feedback Widget (Post-Game Victory Screen)
* Triggered immediately after the victory confetti:
  * **Reaction Bar:** `😍 Loved it` | `😐 Just OK` | `🤯 Too Hard`
  * **Quick Thoughts:** Optional 1-line text input sending comments straight to a developer Discord/Telegram webhook.

---

## 5. Monetization Roadmap (When Audience Scales)

* **"One Partner Pays" Subscription ("Duo Club"):**
  * Modeled after Jackbox and *It Takes Two*.
  * Only one person needs an active pass ($2.99–$3.99/mo) to unlock the full archive, weekend 15×15s, and custom puzzles for both players.
* **Platform Architecture:**
  * **Web / PWA:** Stripe Checkout (low 2.9% fee, Apple Pay / Google Pay support).
  * **Google Play / App Store:** Google Play Billing / StoreKit integration (e.g., via RevenueCat) with cross-platform account entitlement.
* **Ad-Free Clean Experience:** Keep game free of annoying mid-game banners; optional rewarded ads for hints or simple one-time lifetime unlock ($19.99).
