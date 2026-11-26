# CinePilot AI — Provider Integration Layer

## 1. Provider Adapter Architecture

CinePilot AI interfaces with ticketing providers through a uniform, extensible adapter architecture based on `BaseBookingProvider`.

```mermaid
classDiagram
    class BaseBookingProvider {
        +provider_id: str
        +name: str
        +base_url: str
        +is_healthy: bool
        +capabilities: Set~ProviderCapability~
        +search_cities()
        +search_movies(city, query)
        +search_shows(city, movie, date, neighbourhood)
        +get_show_details(show_id)
        +get_seat_map(show_id)
        +initiate_booking(show_id, seats, user_info)
        +confirm_booking(session_id, idempotency_key)
        +get_checkout_url(session_id)
    }

    class BookMyShowAdapter {
        +capabilities: SEARCH_MOVIES, SEARCH_SHOWS, GET_SEAT_MAP, CHECKOUT_HANDOFF
        +initiate_booking()
    }

    class DistrictAdapter {
        +capabilities: SEARCH_MOVIES, SEARCH_SHOWS, GET_SEAT_MAP, CHECKOUT_HANDOFF
        +initiate_booking()
    }

    class SimulatorProviderAdapter {
        +capabilities: ALL (including DIRECT_BOOKING)
        +initiate_booking()
        +confirm_booking()
    }

    BaseBookingProvider <|-- BookMyShowAdapter
    BaseBookingProvider <|-- DistrictAdapter
    BaseBookingProvider <|-- SimulatorProviderAdapter
```

## 2. Capability Matrix

| Feature | BookMyShow | District | Simulator Sandbox |
| :--- | :---: | :---: | :---: |
| **City Discovery** | ✅ Supported | ✅ Supported | ✅ Supported |
| **Movie Search & Metadata** | ✅ Supported | ✅ Supported | ✅ Supported |
| **Showtime Schedules** | ✅ Supported | ✅ Supported | ✅ Supported |
| **Live 2D Seat Maps** | ✅ Supported | ✅ Supported | ✅ Supported |
| **Real-Time Seat Availability** | ✅ Supported | ✅ Supported | ✅ Supported |
| **Seat Hold Session (10 min)** | ✅ Supported | ✅ Supported | ✅ Supported |
| **Official Checkout Handoff** | ✅ Supported | ✅ Supported | ✅ Supported |
| **Direct Sandbox Booking** | 🔒 Handoff Only | 🔒 Handoff Only | ✅ Supported |
| **Cancellation & Release** | ✅ Supported | ✅ Supported | ✅ Supported |

## 3. Provider Safety & Terms Compliance

1. **No Scraping Exploits or CAPTCHA Bypasses**:
   - CinePilot AI strictly uses authorized API endpoints and public schemas. It does not attempt to bypass CAPTCHAs, bot detections, or session tokens.
2. **Payment Security**:
   - Third-party ticketing platforms mandate that end-user financial transactions (UPI, credit/debit cards, net banking) occur within their PCI-DSS compliant checkout environments.
   - When direct merchant booking credentials are not present, CinePilot AI provides an authorized, tamper-proof deep-link handoff directly to the provider's official checkout page with the selected show and seats pre-selected.
3. **Resilience & Circuit Breaking**:
   - The `ProviderRegistry` tracks consecutive failures. If a provider experiences 3 consecutive network failures or 5xx errors, its circuit is automatically tripped, preventing further cascading timeouts.
   - Queries continue unaffected using results from remaining healthy providers.
