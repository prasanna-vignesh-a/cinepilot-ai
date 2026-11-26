"use client";

import React from "react";
import { BookingSession } from "../lib/types";
import { ShieldCheck, Clock, Armchair, AlertCircle, X, Check } from "lucide-react";

interface BookingModalProps {
  session: BookingSession;
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  isConfirming: boolean;
}

export function BookingModal({
  session,
  isOpen,
  onClose,
  onConfirm,
  isConfirming,
}: BookingModalProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm">
      <div className="relative w-full max-w-lg rounded-3xl border border-cinema-700 bg-cinema-900 p-6 shadow-2xl animate-in fade-in zoom-in-95 duration-200">
        {/* Close Button */}
        <button
          onClick={onClose}
          className="absolute right-4 top-4 rounded-full p-1.5 text-slate-400 hover:bg-cinema-800 hover:text-white transition"
        >
          <X className="h-5 w-5" />
        </button>

        {/* Modal Header */}
        <div className="flex items-center space-x-2 text-cinema-gold">
          <ShieldCheck className="h-6 w-6" />
          <h2 className="text-lg font-bold text-white">Explicit Booking Confirmation</h2>
        </div>
        <p className="mt-1 text-xs text-slate-400">
          Review your verified ticket summary before authorizing ticket issuance.
        </p>

        {/* Ticket Snapshot Card */}
        <div className="mt-5 rounded-2xl border border-cinema-800 bg-cinema-850 p-4 space-y-3">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-wider text-cinema-gold">
              {session.provider.toUpperCase()}
            </span>
            <h3 className="text-base font-bold text-white">{session.movie_title}</h3>
            <p className="text-xs text-slate-400 mt-0.5">{session.theatre_name}</p>
          </div>

          <div className="grid grid-cols-2 gap-2 text-xs pt-2 border-t border-cinema-800 text-slate-300">
            <div>
              <span className="text-slate-500 block">Showtime:</span>
              <span className="font-semibold text-white">{session.showtime} ({session.show_date})</span>
            </div>
            <div>
              <span className="text-slate-500 block">Format:</span>
              <span className="font-semibold text-white">{session.screen_format} ({session.screen_name})</span>
            </div>
          </div>

          <div className="pt-2 border-t border-cinema-800 text-xs text-slate-300">
            <span className="text-slate-500 block">Seats ({session.seat_category}):</span>
            <span className="font-bold text-cinema-gold text-sm">{session.seats.join(", ")}</span>
          </div>
        </div>

        {/* Itemized Price Breakdown */}
        <div className="mt-4 space-y-2 rounded-2xl bg-cinema-950/80 p-4 border border-cinema-800 text-xs">
          <div className="flex justify-between text-slate-300">
            <span>Base Tickets ({session.seats.length} × ₹{session.unit_price}):</span>
            <span className="font-medium text-white">₹{session.base_amount.toFixed(2)}</span>
          </div>
          <div className="flex justify-between text-slate-300">
            <span>Convenience Fee:</span>
            <span className="font-medium text-white">₹{session.convenience_fee.toFixed(2)}</span>
          </div>
          <div className="flex justify-between text-slate-300">
            <span>Integrated GST (18%):</span>
            <span className="font-medium text-white">₹{session.tax_amount.toFixed(2)}</span>
          </div>
          <div className="flex justify-between pt-2 border-t border-cinema-800 text-sm font-bold text-white">
            <span>Total Payable:</span>
            <span className="text-cinema-gold text-base">₹{session.total_amount.toFixed(2)}</span>
          </div>
        </div>

        {/* Hold Expiration Notice */}
        <div className="mt-3 flex items-center space-x-2 rounded-xl bg-amber-500/10 p-3 border border-amber-500/20 text-xs text-amber-300">
          <Clock className="h-4 w-4 flex-shrink-0" />
          <span>
            Seats are currently held in a 10-minute lock. No charge will occur until you confirm.
          </span>
        </div>

        {/* Action Buttons */}
        <div className="mt-6 flex space-x-3">
          <button
            onClick={onClose}
            className="flex-1 rounded-xl border border-cinema-700 bg-cinema-800 py-3 text-xs font-semibold text-slate-300 hover:bg-cinema-700 transition"
          >
            Cancel & Release Seats
          </button>
          <button
            onClick={onConfirm}
            disabled={isConfirming}
            className="flex-[2] flex items-center justify-center space-x-2 rounded-xl bg-gradient-to-tr from-cinema-amber to-cinema-gold py-3 text-xs font-bold text-cinema-950 shadow-goldGlow hover:opacity-95 disabled:opacity-40 transition"
          >
            {isConfirming ? (
              <span>Confirming with Provider...</span>
            ) : (
              <>
                <Check className="h-4 w-4" />
                <span>Approve & Complete Booking</span>
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
