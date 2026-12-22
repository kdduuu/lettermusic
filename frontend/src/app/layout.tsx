import { UiIcon } from "@/components/ui-icon";
import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { Suspense } from "react";
import { AuthRouteMarker } from "@/components/auth-route-marker";
import { SiteHeader } from "@/components/site-header";
import { UtilityBar } from "@/components/utility-bar";
import { SiteIntro } from "@/components/site-intro";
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
  title: "Lettermusic",
  description:
    "A social platform to discover, log, rate and share music.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable}`}
    >
      {/* Preserve the tab title and metadata without disabling page translation. */}
      <head translate="no" className="notranslate"/>
      <body>
        <SiteIntro/>
        <a className="skip-link" href="#main-content">Skip to content</a>
        <div className="lm-shell">
          <Suspense fallback={null}><AuthRouteMarker/></Suspense>
          <SiteHeader/>
          <div className="lm-workspace">
            <UtilityBar/>
            <div id="main-content">{children}</div>
            <footer className="lm-footer"><strong translate="no" className="notranslate">Lettermusic.</strong><a href="https://musicbrainz.org/" target="_blank" rel="noreferrer">Music data by MusicBrainz <UiIcon name="arrow-up-right" inline/></a></footer>
          </div>
        </div>
      </body>
    </html>
  );
}
