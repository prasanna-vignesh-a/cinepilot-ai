import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CinePilot AI — Agentic Movie Discovery & Ticket Booking Platform",
  description:
    "Intelligent movie-booking assistant with multi-agent orchestration, live seat intelligence, cross-platform showtime comparison, and safe booking workflows.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-cinema-950 font-sans text-slate-100 antialiased selection:bg-cinema-gold selection:text-cinema-950">
        {children}
      </body>
    </html>
  );
}
