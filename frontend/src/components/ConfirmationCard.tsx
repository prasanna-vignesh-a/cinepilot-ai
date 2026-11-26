"use client";

import React from "react";
import { BookingSession } from "../lib/types";
import { CheckCircle2, Ticket, QrCode, ExternalLink, Download, ArrowLeft } from "lucide-react";

interface ConfirmationCardProps {
  booking: BookingSession;
  onReset: () => void;
}

export function ConfirmationCard({ booking, onReset }: ConfirmationCardProps) {
  return (
    <div className="flex flex-col items-center justify-center min-h-[calc(100vh-4.5rem)] px-4 py-8 bg-cinema-950">
      <div className="w-full max-w-md space-y-6">
        {/* Status Badge */}
        <div className="flex flex-col items-center text-center">
          <div className="flex h-16 w-16 items-center justify-center rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/40 shadow-lg">
            <CheckCircle2 className="h-9 w-9" />
          </div>
          <h2 className="mt-4 text-2xl font-bold text-white">Booking Confirmed!</h2>
          <p className="mt-1 text-xs text-slate-400">
            Verified provider reference issued. Your seats are guaranteed.
          </p>
        </div>

        {/* Digital Ticket Pass */}
        <div className="overflow-hidden rounded-3xl border border-cinema-700 bg-gradient-to-b from-cinema-900 to-cinema-850 shadow-2xl">
          {/* Top Notch Area */}
          <div className="bg-gradient-to-r from-cinema-amber to-cinema-gold p-4 text-cinema-950">
            <div className="flex items-center justify-between text-xs font-bold uppercase tracking-wider">
              <span>{booking.provider.toUpperCase()} TICKETING PASS</span>
              <span>VERIFIED ✓</span>
            </div>
          </div>

          {/* Ticket Details */}
          <div className="p-6 space-y-4">
            <div>
              <span className="text-xs text-slate-400">Movie Title</span>
              <h3 className="text-xl font-bold text-white">{booking.movie_title}</h3>
              <p className="text-xs text-cinema-gold font-medium mt-0.5">
                {booking.theatre_name} • {booking.screen_name} ({booking.screen_format})
              </p>
            </div>

            <div className="grid grid-cols-2 gap-4 rounded-2xl bg-cinema-950/80 p-3.5 border border-cinema-800 text-xs">
              <div>
                <span className="text-slate-500 block">Date & Time</span>
                <span className="font-bold text-white text-sm">{booking.showtime}</span>
                <span className="text-[11px] text-slate-400 block">{booking.show_date}</span>
              </div>
              <div>
                <span className="text-slate-500 block">Seats ({booking.seat_category})</span>
                <span className="font-bold text-cinema-gold text-sm">{booking.seats.join(", ")}</span>
                <span className="text-[11px] text-slate-400 block">{booking.seats.length} Tickets</span>
              </div>
            </div>

            <div className="flex items-center justify-between pt-2 border-t border-cinema-800 text-xs">
              <div>
                <span className="text-slate-500 block">Booking Reference</span>
                <span className="font-mono font-bold text-white text-sm">
                  {booking.provider_reference}
                </span>
              </div>
              <div className="text-right">
                <span className="text-slate-500 block">Total Paid</span>
                <span className="font-bold text-emerald-400 text-base">
                  ₹{booking.total_amount.toFixed(2)}
                </span>
              </div>
            </div>

            {/* QR Code & Barcode Mockup */}
            <div className="flex flex-col items-center justify-center rounded-2xl bg-white p-4 text-cinema-950 shadow-inner">
              <QrCode className="h-28 w-28 text-cinema-950" />
              <span className="mt-2 font-mono text-[10px] tracking-widest text-slate-600 uppercase">
                {booking.provider_reference}
              </span>
            </div>
          </div>

          {/* Footer action */}
          {booking.official_checkout_url && (
            <div className="bg-cinema-950 p-4 border-t border-cinema-800 text-center">
              <a
                href={booking.official_checkout_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center space-x-1.5 text-xs font-semibold text-cinema-gold hover:underline"
              >
                <span>View on official {booking.provider} checkout page</span>
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          )}
        </div>

        {/* Action Buttons */}
        <div className="flex space-x-3">
          <button
            onClick={onReset}
            className="flex-1 flex items-center justify-center space-x-2 rounded-xl border border-cinema-700 bg-cinema-850 py-3 text-xs font-bold text-slate-200 hover:bg-cinema-800 transition"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Search Another Movie</span>
          </button>
        </div>
      </div>
    </div>
  );
}
