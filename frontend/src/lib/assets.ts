// PRITHVIX brand assets live on a placeholder CDN for now.
// TODO: swap these for PRITHVIX-owned media before launch.
const CDN = "https://framerusercontent.com";

// TODO: point this at the real waitlist/demo form before launch.
// For now every CTA scrolls to the final CTA section (#waitlist).
export const WAITLIST_URL = "#waitlist";

export const assets = {
  logo: `${CDN}/images/1PY20NWJOZMNBhvVvQnFnBrjo8.svg?width=156&height=24`,
  favicon: `${CDN}/images/iLs5J0Bv3KVEj83K7hYEjOoKIEI.png`,
  texture: `${CDN}/images/wimD6cmrSw3UJIfW0t63mqUkq0g.png?width=200&height=200`,
  scallopTop: `${CDN}/images/WV9O0sDNPWZR1c3lfX0nVE1hfQ.svg?width=1100&height=27`,
  scallopBottom: `${CDN}/images/goFjQ3eFUUK6HOOhrLO6xRlHio.svg?width=1512&height=40`,
  cloudMask: `${CDN}/images/OBQomMeeKw7CTvWNhkAle5MJec.svg?width=1200&height=1200`,
  pricingMask: `${CDN}/images/D4gR94QJtphO3jPCtHXsFQNV7U.svg?width=400&height=473`,
  kickerStrip: `${CDN}/images/9bjLKx75GPVNOzDmz7kirqNutE.svg?width=495&height=134`,
  kickerBlob: `${CDN}/images/EyQpRbd1Li81dG0da2chzhqbaGA.svg?width=287&height=135`,
  mascot: `${CDN}/images/v34Ox605rLi9RTosFhSTCok48Y.svg?width=269&height=296`,
  salesVideo: `${CDN}/assets/ZNZq9mlrIqg3pbef8NsAOaGyBM4.mp4`,
  testimonialBg: "/landing/testimonials.png",
  penny: `${CDN}/images/de9LerbidJHEhyLZzXP4xOOPBo.png?scale-down-to=1024&width=1089&height=1444`,
  faqMascot: `${CDN}/images/Ve9EOBWnbtmQsGaXkrhwwQxZN0.png?width=435&height=406`,
  shopBg: `${CDN}/images/K1AoL1haV4DCYvFhO0o4hqRF8.png?width=1872&height=1248`,
  stickers: {
    vanGreen: `${CDN}/images/CIwhUX1pmhQEiUkHMXhTq696yn4.png?scale-down-to=512&width=700&height=404`,
    vanRed: `${CDN}/images/t09QigcfeyaSnrY8tUdNoVmfBc.png?width=761&height=439`,
    cup: `${CDN}/images/DZOmXCyB63EMTZKqQeLJjc1gk.png?width=267&height=492`,
    trophy: `${CDN}/images/2oLGQXfyaehuco7OtzPaRavke4.svg?width=600&height=606`,
    cap: `${CDN}/images/BlwbsVkVWHFUDc62zdztDX8oL4.svg?width=641&height=556`,
    bite: `${CDN}/images/0r2KLeJXJ6QrWhe7NERJKXJZHIg.png?width=482&height=480`,
    sparkles: `${CDN}/images/oA4bjCm2xBFrSSMCw59kt2CcYA.svg?width=458&height=458`,
    krack: `${CDN}/images/zRHU82bINVSEv6Fx4Nl6Nvdnhc8.svg?width=717&height=601`,
    bolt: `${CDN}/images/2sVPf9lC6mPmqkgaXjQ999LEHC4.svg?width=361&height=462`,
  },
  heroCards: [
    {
      src: "/landing/learn.png",
      caption: "The pendulum lab: predict, simulate, measure",
      rot: "-6deg",
      y: "26px",
    },
    {
      src: "/landing/atom.png",
      caption: "Atom models you can orbit and inspect",
      rot: "-3deg",
      y: "8px",
    },
    {
      src: "/landing/classroom.png",
      caption: "Hands-on science that sticks",
      rot: "-1deg",
      y: "22px",
    },
    {
      src: "/landing/rural.png",
      caption: "Science for every classroom, everywhere",
      rot: "3deg",
      y: "0px",
    },
    {
      src: "/landing/stem.png",
      caption: "Group experiments, real lab energy",
      rot: "5deg",
      y: "18px",
    },
    {
      src: "/landing/teacher.png",
      caption: "Teacher dashboards with every trial on record",
      rot: "7deg",
      y: "4px",
    },
  ],
  features: {
    lab: "/landing/lab.png",
    predict: "/landing/predictfirstexp.png",
    classroom: "/landing/alabforeveryclassroom.png",
  },
} as const;
