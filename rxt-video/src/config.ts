// ─────────────────────────────────────────────────────────────
//  RxT intro — every timing and every line of copy lives here.
//  Music is 120 BPM → 1 beat = 15 frames @ 30fps. Scene cuts are
//  kept on multiples of 15 so they land on the beat.
// ─────────────────────────────────────────────────────────────
export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const BEAT = 15;

/** Safe zone for Reels/TikTok UI */
export const SAFE = { top: 250, bottom: 250, side: 70 };

export const COLORS = {
  green: "#0B3D2E",
  greenLight: "#1E6B50",
  gold: "#D4A537",
  goldBright: "#F2C94C",
  /** High-contrast opening background: acid gold-lime */
  acid: "#E4D43A",
  cream: "#F6F1E7",
  blush: "#F7DAD3",
  black: "#111111",
  red: "#E5383B",
  marker: "#F5CF4A",
};

export type SceneKey =
  | "intro" | "ring" | "where" | "gym" | "streaming"
  | "trial" | "app" | "ledger" | "total" | "logo";

/** Scene start frame + duration (frames). Order = playback order. */
export const SCENES: Record<SceneKey, { from: number; dur: number }> = {
  intro:     { from: 0,    dur: 75 },  // card → whip → $133
  ring:      { from: 75,   dur: 120 }, // JAN–DEC ring around the number
  where:     { from: 195,  dur: 90 },  // pastel cut, winking coin
  gym:       { from: 285,  dur: 150 }, // sleeping piggy, coins wake it
  streaming: { from: 435,  dur: 120 }, // three TV characters
  trial:     { from: 555,  dur: 150 }, // price tag FREE → $20/mo
  app:       { from: 705,  dur: 105 }, // app opened once
  ledger:    { from: 810,  dur: 150 }, // summary ledger card
  total:     { from: 960,  dur: 105 }, // $532 on radial glow
  logo:      { from: 1065, dur: 135 }, // RxT lockup
};
export const TOTAL_FRAMES = 1200; // 40s

/** Captions: `hl` = words that get the yellow marker swipe. */
export const CAPTIONS: Record<SceneKey, { text: string; hl?: string[]; at?: number }> = {
  intro:     { text: "You're paying for stuff.", hl: [] },
  ring:      { text: "$133 a month.", hl: [], at: 30 },
  where:     { text: "Where's it going?", hl: ["going?"] },
  gym:       { text: "The gym you forgot.", hl: ["forgot."] },
  streaming: { text: "Three streaming apps.", hl: ["Three"] },
  trial:     { text: "A free trial that wasn't.", hl: ["wasn't."] },
  app:       { text: "An app you opened once.", hl: ["once."] },
  ledger:    { text: "Add it all up…", hl: ["up…"] },
  total:     { text: "$532 a year. Gone.", hl: ["Gone."] },
  logo:      { text: "", hl: [] },
};

export const COPY = {
  checkupCard: {
    title: "Financial checkup",
    subtitle: "Monthly subscriptions",
    rows: [
      { label: "Active subscriptions", value: "9" },
      { label: "Used this month", value: "4" },
    ],
    total: "$133",
  },
  bigNumber: "$133",
  perMonth: "/month",
  months: ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"],
  /** Month indices highlighted in red */
  redMonths: [1, 5, 8, 11],
  gymTag: "GYM · $40/mo",
  lastVisit: "Last visit: March",
  streaming: [
    { name: "FLIX", price: "$15.99", screen: "#E5383B" },
    { name: "TUBE+", price: "$13.99", screen: "#4C6FFF" },
    { name: "STRM", price: "$11.99", screen: "#8E44EC" },
  ],
  trialBefore: "FREE",
  trialAfter: "$20/mo",
  appName: "ZenNap",
  appBadge: "Opened 1×",
  appPrice: "$12.99/mo",
  /** Wasted-per-year ledger. Sums to the final total. */
  ledger: [
    { label: "Gym you forgot", value: 199 },
    { label: "Extra streaming apps", value: 143 },
    { label: "“Free” trial", value: 120 },
    { label: "App you opened once", value: 70 },
  ],
  ledgerTitle: "Wasted this year",
  finalTotal: "$532",
  tagline: "Your money needs a checkup.",
  brand: "RxT",
  brandSub: "Your financial health clinic",
};

/** SFX cues (absolute frames). Pops/whooshes sit on scene cuts. */
export const SFX: { src: "pop" | "whoosh" | "coin" | "impact"; at: number; vol?: number }[] = [
  { src: "pop", at: 4 },
  { src: "whoosh", at: 30 },
  { src: "impact", at: 43, vol: 0.9 },
  { src: "pop", at: SCENES.ring.from + 6, vol: 0.4 },
  { src: "pop", at: SCENES.ring.from + 30, vol: 0.4 },
  { src: "whoosh", at: SCENES.where.from - 4 },
  { src: "pop", at: SCENES.where.from + 4 },
  { src: "whoosh", at: SCENES.gym.from - 4 },
  { src: "coin", at: SCENES.gym.from + 60 },
  { src: "coin", at: SCENES.gym.from + 72 },
  { src: "coin", at: SCENES.gym.from + 84 },
  { src: "whoosh", at: SCENES.streaming.from - 4 },
  { src: "pop", at: SCENES.streaming.from + 6 },
  { src: "pop", at: SCENES.streaming.from + 12 },
  { src: "pop", at: SCENES.streaming.from + 18 },
  { src: "whoosh", at: SCENES.trial.from - 4 },
  { src: "pop", at: SCENES.trial.from + 60, vol: 0.9 },
  { src: "whoosh", at: SCENES.app.from - 4 },
  { src: "pop", at: SCENES.app.from + 8 },
  { src: "whoosh", at: SCENES.ledger.from - 4 },
  { src: "pop", at: SCENES.ledger.from + 30, vol: 0.4 },
  { src: "pop", at: SCENES.ledger.from + 38, vol: 0.4 },
  { src: "pop", at: SCENES.ledger.from + 46, vol: 0.4 },
  { src: "pop", at: SCENES.ledger.from + 54, vol: 0.4 },
  { src: "impact", at: SCENES.total.from, vol: 0.8 },
  { src: "coin", at: SCENES.total.from + 6 },
  { src: "whoosh", at: SCENES.logo.from - 4 },
  { src: "coin", at: SCENES.logo.from + 10 },
];
