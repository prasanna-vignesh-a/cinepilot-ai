"use client";

import React, { useState, useEffect } from "react";
import { Navbar } from "../components/Navbar";
import { ChatInterface } from "../components/ChatInterface";
import { SeatMap2D } from "../components/SeatMap2D";
import { ShowtimeComparison } from "../components/ShowtimeComparison";
import { MovieDiscovery } from "../components/MovieDiscovery";
import { BookingModal } from "../components/BookingModal";
import { ConfirmationCard } from "../components/ConfirmationCard";
import { WatchlistModal } from "../components/WatchlistModal";
import { AgentTraceDrawer } from "../components/AgentTraceDrawer";
import {
  Movie,
  Showtime,
  SeatMap,
  BookingSession,
  AgentStepTrace,
  ContiguousSeatBlock,
} from "../lib/types";
import {
  sendChatMessage,
  fetchSeatMap,
  prepareBooking,
  confirmBooking,
} from "../lib/api";

export default function Home() {
  const [currentCity, setCurrentCity] = useState("Bangalore");
  const [activeTab, setActiveTab] = useState("chat");
  const [isChatLoading, setIsChatLoading] = useState(false);

  // Core Data States
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [movies, setMovies] = useState<Movie[]>([]);
  const [showtimes, setShowtimes] = useState<Showtime[]>([]);
  const [currentSeatMap, setCurrentSeatMap] = useState<SeatMap | null>(null);
  const [selectedSeats, setSelectedSeats] = useState<string[]>([]);
  const [seatRecBlocks, setSeatRecBlocks] = useState<ContiguousSeatBlock[]>([]);

  // Booking & Safety States
  const [pendingBookingSession, setPendingBookingSession] = useState<BookingSession | null>(null);
  const [isBookingModalOpen, setIsBookingModalOpen] = useState(false);
  const [isConfirmingBooking, setIsConfirmingBooking] = useState(false);
  const [confirmedBooking, setConfirmedBooking] = useState<BookingSession | null>(null);

  // Observability & Watchlist Modals
  const [agentTraces, setAgentTraces] = useState<AgentStepTrace[]>([]);
  const [isTracesOpen, setIsTracesOpen] = useState(false);
  const [isWatchlistOpen, setIsWatchlistOpen] = useState(false);

  // Initial Seed Load
  useEffect(() => {
    // Initial fetch to load default catalogue
    fetch("/api/v1/movies/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ city: currentCity }),
    })
      .then((r) => r.json())
      .then((data) => setMovies(data))
      .catch(() => {});

    fetch("/api/v1/shows/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ city: currentCity }),
    })
      .then((r) => r.json())
      .then((data) => {
        setShowtimes(data);
        if (data.length > 0) {
          fetchSeatMap(data[0].id).then((sm) => setCurrentSeatMap(sm));
        }
      })
      .catch(() => {});
  }, [currentCity]);

  // Handle Conversational Agent Requests
  const handleSendMessage = async (query: string) => {
    setIsChatLoading(true);
    try {
      const res = await sendChatMessage(query, conversationId, currentCity);
      setConversationId(res.conversation_id);

      if (res.movies && res.movies.length > 0) setMovies(res.movies);
      if (res.showtimes && res.showtimes.length > 0) setShowtimes(res.showtimes);
      if (res.seat_map) setCurrentSeatMap(res.seat_map);
      if (res.seat_recommendations) setSeatRecBlocks(res.seat_recommendations);
      if (res.agent_traces) setAgentTraces(res.agent_traces);

      // Handle booking sessions
      if (res.booking_session) {
        setPendingBookingSession(res.booking_session);
        if (res.requires_approval) {
          setIsBookingModalOpen(true);
        }
      }
      if (res.confirmed_booking) {
        setConfirmedBooking(res.confirmed_booking);
        setIsBookingModalOpen(false);
      }

      return res;
    } finally {
      setIsChatLoading(false);
    }
  };

  // Inspect seat map for a show
  const handleSelectShow = async (showId: string) => {
    try {
      const sm = await fetchSeatMap(showId);
      setCurrentSeatMap(sm);
      setSelectedSeats([]);
      setActiveTab("seats");
    } catch (e) {
      console.error("Failed to load seat map", e);
    }
  };

  // Toggle seat selection
  const handleToggleSeat = (seatId: string) => {
    setSelectedSeats((prev) =>
      prev.includes(seatId) ? prev.filter((id) => id !== seatId) : [...prev, seatId]
    );
  };

  // 1-Click apply recommended seat block
  const handleApplyBlock = (seats: string[]) => {
    setSelectedSeats(seats);
  };

  // Request booking preparation and open approval modal
  const handleRequestBooking = async (showId: string, seats?: string[]) => {
    const targetSeats = seats && seats.length > 0 ? seats : selectedSeats;
    if (targetSeats.length === 0) return;

    try {
      const { booking_session } = await prepareBooking(showId, targetSeats);
      setPendingBookingSession(booking_session);
      setIsBookingModalOpen(true);
    } catch (e: any) {
      alert(`Booking preparation notice: ${e.message}`);
    }
  };

  // User explicitly approves booking
  const handleConfirmApproval = async () => {
    if (!pendingBookingSession) return;
    setIsConfirmingBooking(true);
    try {
      const { confirmed_booking } = await confirmBooking(
        pendingBookingSession.id,
        pendingBookingSession.idempotency_key
      );
      setConfirmedBooking(confirmed_booking);
      setIsBookingModalOpen(false);
      setPendingBookingSession(null);
    } catch (e: any) {
      alert(`Confirmation failed: ${e.message}`);
    } finally {
      setIsConfirmingBooking(false);
    }
  };

  // Reset to search another movie
  const handleReset = () => {
    setConfirmedBooking(null);
    setPendingBookingSession(null);
    setSelectedSeats([]);
    setActiveTab("chat");
  };

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-cinema-950">
      <Navbar
        currentCity={currentCity}
        onCityChange={setCurrentCity}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        onOpenTraces={() => setIsTracesOpen(true)}
        onOpenWatchlist={() => setIsWatchlistOpen(true)}
      />

      <main className="flex-1 overflow-hidden">
        {confirmedBooking ? (
          <ConfirmationCard booking={confirmedBooking} onReset={handleReset} />
        ) : (
          <>
            {activeTab === "chat" && (
              <ChatInterface
                onSendMessage={handleSendMessage}
                isLoading={isChatLoading}
                onSelectShow={handleSelectShow}
                onRequestBooking={handleRequestBooking}
              />
            )}

            {activeTab === "movies" && (
              <MovieDiscovery
                movies={movies}
                onSelectMovie={(title) => {
                  handleSendMessage(`Find shows for ${title}`);
                  setActiveTab("chat");
                }}
              />
            )}

            {activeTab === "shows" && (
              <ShowtimeComparison
                showtimes={showtimes}
                onSelectShow={handleSelectShow}
                onRequestBooking={(showId) => handleRequestBooking(showId)}
              />
            )}

            {activeTab === "seats" && (
              <>
                {currentSeatMap ? (
                  <SeatMap2D
                    seatMap={currentSeatMap}
                    selectedSeats={selectedSeats}
                    onToggleSeat={handleToggleSeat}
                    recommendedBlocks={seatRecBlocks}
                    onApplyBlock={handleApplyBlock}
                    onProceedToBooking={() =>
                      handleRequestBooking(currentSeatMap.show_id, selectedSeats)
                    }
                  />
                ) : (
                  <div className="flex h-full items-center justify-center p-8 text-center text-slate-400">
                    <p>Select a show from the Showtimes or Chat tab to inspect its seat map.</p>
                  </div>
                )}
              </>
            )}
          </>
        )}
      </main>

      {/* Explicit Booking Approval Modal */}
      {pendingBookingSession && (
        <BookingModal
          session={pendingBookingSession}
          isOpen={isBookingModalOpen}
          onClose={() => setIsBookingModalOpen(false)}
          onConfirm={handleConfirmApproval}
          isConfirming={isConfirmingBooking}
        />
      )}

      {/* Observability Traces Slide-Over */}
      <AgentTraceDrawer
        isOpen={isTracesOpen}
        onClose={() => setIsTracesOpen(false)}
        traces={agentTraces}
      />

      {/* Watchlist Modal */}
      <WatchlistModal
        isOpen={isWatchlistOpen}
        onClose={() => setIsWatchlistOpen(false)}
        currentCity={currentCity}
      />
    </div>
  );
}
