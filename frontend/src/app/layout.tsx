import type { Metadata, Viewport } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { assets } from "@/lib/assets";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "PRITHVIX — The Virtual Science Lab for Schools",
  description:
    "PRITHVI LAB (PRITHVIX) brings a real science laboratory into every classroom — immersive 3D experiments, prediction-first learning, and immutable evidence students can trust. Built for teachers and students.",
  icons: {
    icon: assets.favicon,
  },
  openGraph: {
    title: "PRITHVIX — The Virtual Science Lab for Schools",
    description:
      "PRITHVI LAB (PRITHVIX) brings a real science laboratory into every classroom — immersive 3D experiments, prediction-first learning, and immutable evidence students can trust. Built for teachers and students.",
    type: "website",
  },
};

export const viewport: Viewport = {
  themeColor: "#f7f6f0",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      data-scroll-behavior="smooth"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}
