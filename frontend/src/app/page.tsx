import { Header } from "@/components/landing/Header";
import { Hero } from "@/components/landing/Hero";
import { Sales } from "@/components/landing/Sales";
import { Features } from "@/components/landing/Features";
import { InsidePrithvix } from "@/components/landing/InsidePrithvix";
import { Testimonials } from "@/components/landing/Testimonials";
import { Pricing } from "@/components/landing/Pricing";
import { Partnership } from "@/components/landing/Partnership";
import { EquipmentNetwork } from "@/components/landing/EquipmentNetwork";
import { Faq } from "@/components/landing/Faq";
import { FinalCta } from "@/components/landing/FinalCta";
import { Footer } from "@/components/landing/Footer";

export default function Home() {
  return (
    <>
      <Header />
      <main>
        <Hero />
        <Sales />
        <Features />
        <InsidePrithvix />
        <Testimonials />
        <Pricing />
        <Partnership />
        <EquipmentNetwork />
        <Faq />
        <FinalCta />
      </main>
      <Footer />
    </>
  );
}
