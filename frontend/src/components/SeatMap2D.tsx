"use client";

import React, { useState } from "react";
import { SeatMap, Seat, ContiguousSeatBlock } from "../lib/types";
import { Sparkles, Check, Info, ShieldAlert } from "lucide-react";

interface SeatMap2DProps {
  seatMap: SeatMap;
  selectedSeats: string[];
  onToggleSeat: (seatId: string) => void;
  recommendedBlocks?: ContiguousSeatBlock[];
  onApplyBlock: (seats: string[]) => void;
  onProceedToBooking: () => void;
}

export function SeatMap2D({
  seatMap,
  selectedSeats,
  onToggleSeat,
  recommendedBlocks = [],
  onApplyBlock,
  onProceedToBooking,
}: SeatMap2DProps) {
  const [hoveredSeat, setHoveredSeat] = useState<Seat | null>(null);

  // Compute total price of selected seats
  let totalPrice = 0;
  for (const sId of selectedSeats) {
    const row = sId[0];
    const num = sId.slice(1);
    const seatObj = seatMap.seats_by_row[row]?.find((s) => s.number === num);
    if (seatObj) totalPrice += seatObj.price;
  }

  return (
    <div className="flex flex-col h-full overflow-y-auto px-4 py-6 bg-cinema-950">
      <div className="mx-auto w-full max-w-5xl space-y-6">
        {/* Theatre & Screen Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-cinema-800 pb-4">
          <div>
            <h2 className="text-xl font-bold text-white">{seatMap.theatre_name}</h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Screen: <span className="text-cinema-gold font-medium">{seatMap.screen_name}</span> • Total Seats: {seatMap.total_rows * seatMap.total_columns}
            </p>
          </div>
          <div className="mt-3 sm:mt-0 flex items-center space-x-3 text-xs">
            {Object.entries(seatMap.category_prices).map(([cat, price]) => (
              <div key={cat} className="flex items-center space-x-1.5 rounded-md bg-cinema-900 px-2.5 py-1 border border-cinema-800">
                <span className="font-semibold text-white">{cat}:</span>
                <span className="text-cinema-gold font-bold">₹{price}</span>
              </div>
            ))}
          </div>
        </div>

        {/* AI Contiguous Block Recommendation Widget */}
        {recommendedBlocks.length > 0 && (
          <div className="rounded-xl border border-cinema-gold/40 bg-gradient-to-r from-cinema-900 to-cinema-850 p-4 shadow-goldGlow">
            <div className="flex items-center space-x-2 text-cinema-gold text-xs font-bold uppercase tracking-wider">
              <Sparkles className="h-4 w-4" />
              <span>AI Seat Intelligence Recommendations</span>
            </div>
            <div className="mt-2.5 grid gap-2.5 sm:grid-cols-3">
              {recommendedBlocks.map((block, idx) => {
                const isSelected = block.seat_ids.every((id) => selectedSeats.includes(id));
                return (
                  <div
                    key={idx}
                    onClick={() => onApplyBlock(block.seat_ids)}
                    className={`cursor-pointer rounded-lg border p-2.5 transition ${
                      isSelected
                        ? "border-cinema-gold bg-cinema-gold/15"
                        : "border-cinema-800 bg-cinema-900/60 hover:border-cinema-gold/60"
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-bold text-white">
                        Row {block.row} ({block.seats.join(", ")})
                      </span>
                      <span className="text-[11px] font-bold text-emerald-400">
                        {Math.round(block.score * 100)}% Match
                      </span>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-400 line-clamp-2">
                      {block.reason}
                    </p>
                    <div className="mt-2 flex items-center justify-between text-[11px] pt-1.5 border-t border-cinema-800/80">
                      <span className="text-slate-300 font-medium">{block.category} • ₹{block.total_price}</span>
                      <span className={`text-[11px] font-bold ${isSelected ? "text-cinema-gold" : "text-slate-400"}`}>
                        {isSelected ? "Selected ✓" : "Click to select"}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Cinema Curved Screen View */}
        <div className="py-6 text-center">
          <div className="curved-screen mb-2" />
          <span className="text-[11px] font-semibold tracking-widest uppercase text-slate-500">
            All Eyes This Way • Cinema Screen
          </span>
        </div>

        {/* 2D Grid Layout */}
        <div className="overflow-x-auto pb-4 scrollbar-none">
          <div className="inline-block min-w-full text-center">
            <div className="inline-flex flex-col space-y-2">
              {seatMap.rows.map((rowName) => {
                const rowSeats = seatMap.seats_by_row[rowName] || [];
                return (
                  <div key={rowName} className="flex items-center justify-center space-x-1.5 sm:space-x-2">
                    {/* Row Label Left */}
                    <span className="w-5 text-xs font-bold text-slate-400 select-none">
                      {rowName}
                    </span>

                    {/* Seat Nodes */}
                    <div className="flex items-center space-x-1">
                      {rowSeats.map((seat) => {
                        const isSelected = selectedSeats.includes(seat.seat_id);
                        const isBooked = seat.status === "booked";
                        const isHeld = seat.status === "held";
                        const isAisleGap = seatMap.aisle_columns.includes(seat.column_index + 1);

                        let bgClass = "bg-cinema-900 border-cinema-700 hover:border-cinema-gold text-slate-300";
                        if (isBooked) {
                          bgClass = "bg-slate-800/40 border-slate-800 text-slate-600 cursor-not-allowed";
                        } else if (isHeld) {
                          bgClass = "bg-amber-950/40 border-amber-800/60 text-amber-500 cursor-not-allowed";
                        } else if (isSelected) {
                          bgClass = "bg-gradient-to-tr from-cinema-amber to-cinema-gold border-white text-cinema-950 font-bold shadow-goldGlow";
                        }

                        return (
                          <React.Fragment key={seat.seat_id}>
                            <button
                              disabled={isBooked || isHeld}
                              onClick={() => onToggleSeat(seat.seat_id)}
                              onMouseEnter={() => setHoveredSeat(seat)}
                              onMouseLeave={() => setHoveredSeat(null)}
                              className={`h-7 w-7 sm:h-8 sm:w-8 rounded-t-lg rounded-b-sm border text-[11px] transition-all flex items-center justify-center font-mono ${bgClass}`}
                              title={`${seat.seat_id} - ${seat.category} - ₹${seat.price} (${seat.status})`}
                            >
                              {seat.number}
                            </button>

                            {/* Render visual aisle space */}
                            {isAisleGap && <div className="w-4 sm:w-6" />}
                          </React.Fragment>
                        );
                      })}
                    </div>

                    {/* Row Label Right */}
                    <span className="w-5 text-xs font-bold text-slate-400 select-none">
                      {rowName}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Legend */}
        <div className="flex flex-wrap items-center justify-center gap-4 border-t border-cinema-800 pt-4 text-xs text-slate-400">
          <div className="flex items-center space-x-1.5">
            <div className="h-4 w-4 rounded-t border border-cinema-700 bg-cinema-900" />
            <span>Available</span>
          </div>
          <div className="flex items-center space-x-1.5">
            <div className="h-4 w-4 rounded-t border border-white bg-cinema-gold shadow-goldGlow" />
            <span className="text-white font-medium">Selected</span>
          </div>
          <div className="flex items-center space-x-1.5">
            <div className="h-4 w-4 rounded-t border border-slate-800 bg-slate-800/40" />
            <span>Booked</span>
          </div>
          <div className="flex items-center space-x-1.5">
            <div className="h-4 w-4 rounded-t border border-amber-800 bg-amber-950/40" />
            <span>Held</span>
          </div>
        </div>

        {/* Floating Selection Summary Bar */}
        <div className="sticky bottom-0 rounded-2xl border border-cinema-700 bg-cinema-900/95 p-4 backdrop-blur-md shadow-2xl flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2">
              <span className="text-xs text-slate-400">Selected ({selectedSeats.length}):</span>
              <span className="font-bold text-cinema-gold text-sm">
                {selectedSeats.length > 0 ? selectedSeats.join(", ") : "None"}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Estimated Total: <span className="font-bold text-white text-base">₹{totalPrice}</span> (plus taxes & fees)
            </p>
          </div>

          <button
            onClick={onProceedToBooking}
            disabled={selectedSeats.length === 0}
            className="flex items-center justify-center space-x-2 rounded-xl bg-gradient-to-tr from-cinema-amber to-cinema-gold px-6 py-3 text-sm font-bold text-cinema-950 shadow-goldGlow hover:opacity-95 disabled:opacity-30 transition"
          >
            <span>Proceed to Review & Booking</span>
            <Check className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
