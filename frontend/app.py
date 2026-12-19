# import uuid
# from datetime import date
# import requests
# import pandas as pd
# import streamlit as st

# st.set_page_config(
#     page_title="BusFlow | Bus Ticket Booking",
#     page_icon="🚌",
#     layout="wide",
#     initial_sidebar_state="expanded",
# )

# DEFAULT_API_URL = "http://127.0.0.1:5000"


# def initialise_state():
#     defaults = {
#         "api_url": DEFAULT_API_URL,
#         "customer_user_id": 1,
#         "visitor_registered": False,
#         "visitor_session_id": str(uuid.uuid4()),
#         "selected_journey": None,
#         "active_holds": None,
#         "admin_logged_in": False,
#         "admin_name": None,
#         "api_session": requests.Session(),
#         "customer_session": requests.Session(),
#         "user_logged_in": False,
#         "user_id": None,
#         "user_name": None,
#     }
#     for key, value in defaults.items():
#         if key not in st.session_state:
#             st.session_state[key] = value


# initialise_state()


# # -------------------------- API HELPERS --------------------------

# def api_url(path):
#     return st.session_state.api_url.rstrip("/") + path


# def api_get(path, params=None, admin=False):
#     client = st.session_state.api_session if admin else requests
#     response = client.get(api_url(path), params=params, timeout=15)
#     return response


# def api_post(path, payload, admin=False):
#     client = st.session_state.api_session if admin else requests
#     response = client.post(api_url(path), json=payload, timeout=20)
#     return response


# def response_data(response):
#     try:
#         data = response.json()
#     except ValueError:
#         data = {"error": response.text or "The server returned an invalid response."}

#     if not response.ok:
#         message = data.get("error") or data.get("message") or response.reason
#         raise RuntimeError(f"HTTP {response.status_code}: {message}")

#     return data


# def show_api_error(error):
#     st.error(str(error))


# # def register_visitor_once():
# #     if st.session_state.visitor_registered:
# #         return

# #     try:
# #         response = api_post(
# #             "/api/visitors",
# #             {"session_id": st.session_state.visitor_session_id},
# #         )
# #         response_data(response)
# #         st.session_state.visitor_registered = True
# #     except requests.RequestException:
# #         # The app can still be opened if the backend is temporarily unavailable.
# #         pass
# #     except RuntimeError:
# #         pass
# def register_visitor_once():

#     if st.session_state.get("visitor_registered", False):
#         return

#     try:
#         response = api_post(
#             "/api/visitors",
#             {
#                 "session_id": st.session_state["visitor_session_id"]
#             },
#         )

#         response_data(response)
#         st.session_state["visitor_registered"] = True

#     except requests.RequestException as error:
#         st.warning(f"Visitor registration failed: {error}")

#     except RuntimeError as error:
#         st.warning(f"Visitor registration failed: {error}")

# register_visitor_once()


# # -------------------------- STYLE --------------------------

# st.markdown(
#     """
#     <style>
#     .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
#     .hero {
#         padding: 1.4rem 1.6rem;
#         border-radius: 16px;
#         background: linear-gradient(115deg, #102a43, #176b87);
#         color: white;
#         margin-bottom: 1.2rem;
#     }
#     .hero h1 {color: white; margin-bottom: 0.25rem;}
#     .hero p {color: #e4f1f7; margin-bottom: 0;}
#     div[data-testid="stMetric"] {
#         background: #f3f7fa;
#         border: 1px solid #e1eaf0;
#         padding: 12px;
#         border-radius: 12px;
#     }
#     </style>
#     """,
#     unsafe_allow_html=True,
# )


# # -------------------------- SEAT MAP HELPERS --------------------------

# MAX_SEATS_PER_BOOKING = 6   # UI limit only; the backend allows up to 40
# SEATS_PER_ROW = 4           # 2 + aisle + 2 layout

# st.markdown(
#     """
#     <style>
#     /* ---------- bus body ---------- */
#     .st-key-seatmap {
#         max-width: 340px;
#         margin: 0 auto;
#         padding: 14px 18px 18px;
#         background: linear-gradient(180deg, #f8fbfd 0%, #eaf2f7 100%);
#         border: 2px solid #c3d4e0;
#         border-radius: 44px 44px 18px 18px;
#         box-shadow: 0 12px 32px rgba(16, 42, 67, 0.14);
#     }
#     .st-key-seatmap [data-testid="stVerticalBlock"] { gap: 0.45rem; }
#     .st-key-seatmap [data-testid="stHorizontalBlock"] {
#         gap: 0.45rem;
#         flex-wrap: nowrap !important;          /* keep 2+2 layout on phones */
#         align-items: center;
#     }
#     .st-key-seatmap [data-testid="stColumn"] {
#         min-width: 0 !important;
#         flex: 1 1 0 !important;
#     }

#     .bus-front {
#         display: flex; justify-content: space-between; align-items: center;
#         padding: 4px 6px 12px; margin-bottom: 6px;
#         border-bottom: 2px dashed #c3d4e0;
#         font-size: 0.78rem; font-weight: 600; color: #52708a;
#         letter-spacing: 0.04em; text-transform: uppercase;
#     }
#     .bus-front .wheel { font-size: 1.5rem; line-height: 1; }
#     .bus-rear {
#         text-align: center; margin-top: 8px; padding-top: 8px;
#         border-top: 2px dashed #c3d4e0;
#         font-size: 0.7rem; font-weight: 600; color: #8aa0b2;
#         letter-spacing: 0.18em; text-transform: uppercase;
#     }
#     .row-no {
#         text-align: center; font-size: 0.68rem; font-weight: 600;
#         color: #9db1c1;
#     }

#     /* ---------- seats ---------- */
#     [class*="st-key-seat_"],
#     [class*="st-key-seat_"] button { width: 100%; }

#     [class*="st-key-seat_"] button {
#         height: 46px; min-height: 46px; padding: 0;
#         border-radius: 12px 12px 6px 6px;
#         border: 2px solid #9ec5d6;
#         border-bottom-width: 5px;               /* seat-cushion look */
#         background: #e8f6fb;
#         color: #0f4c5c;
#         transition: transform .12s ease, box-shadow .12s ease, background .12s;
#     }
#     [class*="st-key-seat_"] button p {
#         color: inherit; font-weight: 700; font-size: 0.9rem; margin: 0;
#     }
#     [class*="st-key-seat_available_"] button:hover {
#         transform: translateY(-2px);
#         background: #d3eef7; border-color: #4aa3c2;
#         box-shadow: 0 6px 12px rgba(23, 107, 135, 0.25);
#     }
#     [class*="st-key-seat_selected_"] button {
#         background: #16a34a; border-color: #0f7a37; color: #ffffff;
#         box-shadow: 0 6px 14px rgba(22, 163, 74, 0.35);
#     }
#     [class*="st-key-seat_selected_"] button:hover {
#         background: #15803d; border-color: #0f7a37; color: #ffffff;
#     }
#     [class*="st-key-seat_held_"] button:disabled {
#         background: #fef3c7; border-color: #f2b84b; color: #92400e;
#     }
#     [class*="st-key-seat_booked_"] button:disabled {
#         background: #e2e8f0; border-color: #cbd5e1; color: #94a3b8;
#     }
#     [class*="st-key-seat_blocked_"] button:disabled {
#         background: repeating-linear-gradient(
#             45deg, #f1f5f9, #f1f5f9 6px, #e2e8f0 6px, #e2e8f0 12px);
#         border-color: #cbd5e1; color: #94a3b8;
#     }
#     [class*="st-key-seat_"] button:disabled {
#         opacity: 1; cursor: not-allowed;
#     }

#     /* ---------- legend + selection panel ---------- */
#     .legend { display: flex; flex-wrap: wrap; gap: 8px 16px; margin: 4px 0 14px; }
#     .legend span { display: inline-flex; align-items: center; gap: 6px;
#                    font-size: 0.82rem; color: #475569; }
#     .legend i { width: 16px; height: 16px; border-radius: 5px 5px 3px 3px;
#                 border: 2px solid; border-bottom-width: 3px; display: inline-block; }
#     .lg-available { background:#e8f6fb; border-color:#9ec5d6; }
#     .lg-selected  { background:#16a34a; border-color:#0f7a37; }
#     .lg-held      { background:#fef3c7; border-color:#f2b84b; }
#     .lg-booked    { background:#e2e8f0; border-color:#cbd5e1; }

#     .pick-card {
#         padding: 16px 18px; border-radius: 16px;
#         background: #ffffff; border: 1px solid #e1eaf0;
#         box-shadow: 0 4px 16px rgba(16, 42, 67, 0.06);
#         margin-bottom: 12px;
#     }
#     .pick-card h4 { margin: 0 0 4px; font-size: 1rem; color: #102a43; }
#     .pick-card .sub { font-size: 0.82rem; color: #64748b; margin-bottom: 10px; }
#     .chip {
#         display: inline-block; margin: 0 6px 6px 0; padding: 4px 12px;
#         border-radius: 999px; font-weight: 700; font-size: 0.85rem;
#         background: #dcfce7; color: #166534; border: 1px solid #86efac;
#     }
#     .empty-pick { color: #94a3b8; font-size: 0.9rem; }
#     </style>
#     """,
#     unsafe_allow_html=True,
# )


# def seat_sort_key(seat):
#     """Seat numbers arrive as text ('1','10','2'...), so sort numerically."""
#     number = str(seat["seat_number"])
#     return (0, int(number), "") if number.isdigit() else (1, 0, number)


# def load_seats(journey_id, force=False):
#     """Fetch seats once per journey and cache them in session state.

#     Streamlit reruns the script on every click. Without this cache each seat
#     click would hit the API again (and write a SEAT_AVAILABILITY_VIEWED log).
#     """
#     cache = st.session_state.setdefault("seat_cache", {})
#     if force or journey_id not in cache:
#         data = response_data(api_get(f"/api/journeys/{journey_id}/seats"))
#         cache[journey_id] = data.get("seats", [])
#     return cache[journey_id]


# def invalidate_seats(journey_id):
#     st.session_state.setdefault("seat_cache", {}).pop(journey_id, None)


# def toggle_seat(sel_key, seat_id):
#     chosen = list(st.session_state.get(sel_key, []))
#     if seat_id in chosen:
#         chosen.remove(seat_id)
#     elif len(chosen) >= MAX_SEATS_PER_BOOKING:
#         st.toast(f"You can select up to {MAX_SEATS_PER_BOOKING} seats.", icon="⚠️")
#     else:
#         chosen.append(seat_id)
#     st.session_state[sel_key] = chosen


# def render_seat_map(seats, journey_id, sel_key):
#     """Draw the bus as a grid of clickable seat boxes. Returns selected ids."""
#     seats = sorted(seats, key=seat_sort_key)
#     available_ids = {s["seat_id"] for s in seats if s["status"] == "AVAILABLE"}

#     # Drop selections that were taken by someone else since the last refresh.
#     chosen = [i for i in st.session_state.get(sel_key, []) if i in available_ids]
#     st.session_state[sel_key] = chosen

#     state_names = {"AVAILABLE": "available", "HELD": "held", "BOOKED": "booked"}

#     with st.container(key="seatmap"):
#         st.markdown(
#             '<div class="bus-front"><span>Entry</span>'
#             '<span>Driver <span class="wheel">🛞</span></span></div>',
#             unsafe_allow_html=True,
#         )

#         for start in range(0, len(seats), SEATS_PER_ROW):
#             row_seats = seats[start:start + SEATS_PER_ROW]
#             cols = st.columns([1, 1, 0.55, 1, 1])
#             slots = [cols[0], cols[1], cols[3], cols[4]]   # cols[2] = aisle
#             cols[2].markdown(
#                 f'<div class="row-no">{start // SEATS_PER_ROW + 1}</div>',
#                 unsafe_allow_html=True,
#             )

#             for position, (slot, seat) in enumerate(zip(slots, row_seats)):
#                 seat_id = seat["seat_id"]
#                 if seat_id in chosen:
#                     state = "selected"
#                 else:
#                     state = state_names.get(seat["status"], "blocked")

#                 where = "Window" if position in (0, 3) else "Aisle"
#                 tips = {
#                     "available": f"Seat {seat['seat_number']} · {where} · click to select",
#                     "selected": f"Seat {seat['seat_number']} · {where} · click to unselect",
#                     "held": f"Seat {seat['seat_number']} · temporarily held",
#                     "booked": f"Seat {seat['seat_number']} · already booked",
#                     "blocked": f"Seat {seat['seat_number']} · out of service",
#                 }
#                 interactive = state in ("available", "selected")

#                 slot.button(
#                     str(seat["seat_number"]),
#                     key=f"seat_{state}_{journey_id}_{seat_id}",
#                     help=tips[state],
#                     disabled=not interactive,
#                     on_click=toggle_seat if interactive else None,
#                     args=(sel_key, seat_id) if interactive else None,
#                 )

#         st.markdown('<div class="bus-rear">Rear</div>', unsafe_allow_html=True)

#     return chosen



# # -------------------------- SIDEBAR --------------------------

# with st.sidebar:
#     st.title("🚌 BusFlow")
#     st.caption("Smart Bus Ticket Booking System")

#     st.text_input(
#         "Flask API URL",
#         key="api_url",
#         help="Keep the Flask backend running while using this frontend.",
#     )

#     page = st.radio(
#         "Navigation",
#         [
#             "Home",
#             "Search Buses & Book",
#             "My Bookings",
#             "Admin Dashboard",
#         ],
#     )

#     st.divider()
#     st.number_input(
#         "Demo customer user ID",
#         min_value=1,
#         step=1,
#         key="customer_user_id",
#         help=(
#             "The current backend customer APIs accept user_id directly. "
#             "This is a demo selector, not customer authentication."
#         ),
#     )

#     st.caption("Frontend: Streamlit")
#     st.caption("Backend: Flask REST API")
#     st.caption("Database: PostgreSQL")


# # -------------------------- HOME --------------------------

# if page == "Home":
#     st.markdown(
#         """
#         <div class="hero">
#             <h1>Welcome to BusFlow</h1>
#             <p>Plan your journey, select your seats and manage your bookings.</p>
#         </div>
#         """,
#         unsafe_allow_html=True,
#     )

#     left, right = st.columns([2, 1])

#     with left:
#         st.subheader("Your journey, made simpler")
#         st.write(
#             "Search scheduled buses, check live seat availability, "
#             "hold seats temporarily and confirm your booking."
#         )
#         st.info(
#             "Seat holds are temporary. Your backend currently reserves "
#             "held seats for five minutes."
#         )

#     with right:
#         st.subheader("Visitor statistics")
#         try:
#             stats = response_data(api_get("/api/visitors/count"))
#             m1, m2 = st.columns(2)
#             m1.metric("Unique visitors", stats.get("unique_visitors", 0))
#             m2.metric("Total visits", stats.get("total_visits", 0))
#         except Exception as error:
#             show_api_error(error)

#     st.divider()
#     st.subheader("How booking works")
#     c1, c2, c3 = st.columns(3)
#     c1.markdown("### 1. Search\nEnter source, destination and travel date.")
#     c2.markdown("### 2. Select seats\nChoose available seats and hold them.")
#     c3.markdown("### 3. Confirm\nConfirm before the five-minute hold expires.")


# # -------------------------- SEARCH AND BOOK --------------------------

# elif page == "Search Buses & Book":
#     st.title("Search buses")
#     st.write("Find scheduled journeys and choose your seats.")

#     with st.form("journey_search_form"):
#         col1, col2, col3 = st.columns(3)
#         source = col1.text_input("From", placeholder="Chennai")
#         destination = col2.text_input("To", placeholder="Coimbatore")
#         travel_date = col3.date_input("Travel date", value=date.today())

#         submitted = st.form_submit_button("Search journeys", type="primary")

#     if submitted:
#         if not source.strip() or not destination.strip():
#             st.warning("Please enter both source and destination.")
#         else:
#             try:
#                 data = response_data(
#                     api_get(
#                         "/api/journeys/search",
#                         params={
#                             "source": source.strip(),
#                             "destination": destination.strip(),
#                             "date": travel_date.isoformat(),
#                         },
#                     )
#                 )
#                 st.session_state.search_results = data.get("journeys", [])
#                 st.session_state.selected_journey = None
#                 st.session_state.active_holds = None
#             except Exception as error:
#                 show_api_error(error)

#     journeys = st.session_state.get("search_results", [])

#     if journeys:
#         st.success(f"Found {len(journeys)} journey(s).")

#         journey_labels = {
#             (
#                 f"Journey {j['journey_id']} | {j['bus_no']} | "
#                 f"{j['source']} → {j['destination']} | "
#                 f"{j['departure'][11:16]}"
#             ): j
#             for j in journeys
#         }

#         chosen_label = st.selectbox(
#             "Select a journey",
#             list(journey_labels.keys()),
#         )
#         chosen_journey = journey_labels[chosen_label]

#         # if st.button("View seats", type="primary"):
#         #     st.session_state.selected_journey = chosen_journey
#         #     st.session_state.active_holds = None
#         #     invalidate_seats(chosen_journey["journey_id"])
#         #     st.rerun()

#         if st.button("View seats", type="primary"):
#             st.session_state.selected_journey = chosen_journey

#             # Do not clear active_holds here.
#             # Preserve the customer's existing hold information.

#             invalidate_seats(chosen_journey["journey_id"])
#             st.rerun()

#     elif "search_results" in st.session_state:
#         st.info("No scheduled journeys were found for this search.")

#     selected = st.session_state.get("selected_journey")

#     if selected:
#         st.divider()
#         st.subheader(
#             f"{selected['source']} → {selected['destination']}"
#         )
#         st.caption(
#             f"Journey ID: {selected['journey_id']} | "
#             f"Bus: {selected['bus_no']} | "
#             f"Departure: {selected['departure']} | "
#             f"Arrival: {selected['arrival']}"
#         )

#         try:
#             journey_id = selected["journey_id"]
#             seats = load_seats(journey_id)

#             status_counts = {}
#             for seat in seats:
#                 status_counts[seat["status"]] = (
#                     status_counts.get(seat["status"], 0) + 1
#                 )

#             metrics = st.columns(4)
#             metrics[0].metric("Total seats", len(seats))
#             metrics[1].metric("Available", status_counts.get("AVAILABLE", 0))
#             metrics[2].metric("Held", status_counts.get("HELD", 0))
#             metrics[3].metric("Booked", status_counts.get("BOOKED", 0))

#             sel_key = f"selected_seats_{journey_id}"
#             seat_label = {s["seat_id"]: s["seat_number"] for s in seats}

#             map_col, panel_col = st.columns([1.1, 1], gap="large")

#             with map_col:
#                 chosen = render_seat_map(seats, journey_id, sel_key)

#             with panel_col:
#                 st.markdown(
#                     """
#                     <div class="legend">
#                         <span><i class="lg-available"></i>Available</span>
#                         <span><i class="lg-selected"></i>Selected</span>
#                         <span><i class="lg-held"></i>Held</span>
#                         <span><i class="lg-booked"></i>Booked</span>
#                     </div>
#                     """,
#                     unsafe_allow_html=True,
#                 )

#                 if chosen:
#                     chips = "".join(
#                         f'<span class="chip">{seat_label[i]}</span>'
#                         for i in chosen
#                     )
#                     body = chips
#                 else:
#                     body = (
#                         '<span class="empty-pick">'
#                         "Tap a seat on the bus to select it.</span>"
#                     )
#                 st.markdown(
#                     f"""
#                     <div class="pick-card">
#                         <h4>Your selection ({len(chosen)}/{MAX_SEATS_PER_BOOKING})</h4>
#                         <div class="sub">Window seats are the outer columns.</div>
#                         {body}
#                     </div>
#                     """,
#                     unsafe_allow_html=True,
#                 )

#                 if st.button(
#                     "Hold selected seats for 5 minutes",
#                     type="primary",
#                     disabled=not chosen,
#                 ):
#                     try:
#                         hold_data = response_data(
#                             api_post(
#                                 "/api/seat-holds",
#                                 {
#                                     "journey_id": int(journey_id),
#                                     "seat_id": chosen,
#                                     "user_id": int(
#                                         st.session_state.customer_user_id
#                                     ),
#                                 },
#                             )
#                         )
#                         st.session_state.active_holds = {
#                             "journey_id": journey_id,
#                             "user_id": st.session_state.customer_user_id,
#                             "holds": hold_data.get("holds", []),
#                         }
#                         st.session_state[sel_key] = []
#                         invalidate_seats(journey_id)
#                         st.success(hold_data.get("message", "Seats held."))
#                         st.rerun()
#                     except Exception as error:
#                         invalidate_seats(journey_id)   # map may be stale
#                         show_api_error(error)

#                 st.button(
#                     "🔄 Refresh seat availability",
#                     on_click=invalidate_seats,
#                     args=(journey_id,),
#                 )

#                 with st.expander("View seats as a table"):
#                     st.dataframe(
#                         pd.DataFrame(
#                             [
#                                 {
#                                     "Seat": s["seat_number"],
#                                     "Type": s.get("seat_type", "Standard"),
#                                     "Status": s["status"],
#                                 }
#                                 for s in sorted(seats, key=seat_sort_key)
#                             ]
#                         ),
#                         use_container_width=True,
#                         hide_index=True,
#                     )

#             active_holds = st.session_state.get("active_holds")
#             if (
#                 active_holds
#                 and active_holds["journey_id"] == selected["journey_id"]
#                 and active_holds["user_id"] == st.session_state.customer_user_id
#             ):
#                 st.divider()
#                 st.subheader("Your active seat hold")
#                 st.warning(
#                     "Your seats are temporarily held. Confirm before the "
#                     "five-minute expiry time."
#                 )

#                 hold_rows = active_holds["holds"]
#                 st.dataframe(
#                     pd.DataFrame(hold_rows),
#                     use_container_width=True,
#                     hide_index=True,
#                 )

#                 if st.button("Confirm booking", type="primary"):
#                     try:
#                         confirmation = response_data(
#                             api_post(
#                                 "/api/bookings",
#                                 {
#                                     "user_id": int(
#                                         st.session_state.customer_user_id
#                                     ),
#                                     "journey_id": int(selected["journey_id"]),
#                                     "hold_ids": [
#                                         int(item["hold_id"])
#                                         for item in hold_rows
#                                     ],
#                                 },
#                             )
#                         )
#                         st.success(confirmation.get("message", "Booking confirmed!"))
#                         st.json(confirmation)
#                         st.session_state.active_holds = None
#                         st.session_state.search_results = []
#                         invalidate_seats(selected["journey_id"])
#                     except Exception as error:
#                         show_api_error(error)

#         except Exception as error:
#             show_api_error(error)


# # -------------------------- BOOKING HISTORY --------------------------

# elif page == "My Bookings":
#     st.title("My bookings")

#     user_id = int(st.session_state.customer_user_id)
#     st.caption(f"Showing booking history for demo customer ID {user_id}.")

#     if st.button("Refresh booking history"):
#         st.rerun()

#     try:
#         data = response_data(api_get(f"/api/users/{user_id}/bookings"))
#         bookings = data.get("bookings", [])

#         st.metric("Total bookings", data.get("total_bookings", len(bookings)))

#         if not bookings:
#             st.info("No bookings found for this customer.")
#         else:
#             frame = pd.DataFrame(bookings)
#             st.dataframe(frame, use_container_width=True, hide_index=True)

#             cancellable = [
#                 booking for booking in bookings
#                 if booking.get("booking_status") == "CONFIRMED"
#             ]

#             if cancellable:
#                 st.subheader("Cancel a ticket")
#                 booking_options = {
#                     (
#                         f"Booking {b['booking_id']} | "
#                         f"{b['source']} → {b['destination']} | "
#                         f"Seat {b['seat_number']}"
#                     ): b
#                     for b in cancellable
#                 }

#                 selected_booking_label = st.selectbox(
#                     "Select confirmed booking",
#                     list(booking_options.keys()),
#                 )

#                 if st.button("Cancel selected ticket"):
#                     booking = booking_options[selected_booking_label]
#                     try:
#                         result = response_data(
#                             api_post(
#                                 f"/api/bookings/{booking['booking_id']}/cancel",
#                                 {"user_id": user_id},
#                             )
#                         )
#                         st.success(result.get("message", "Ticket cancelled."))
#                         st.json(result)
#                         st.rerun()
#                     except Exception as error:
#                         show_api_error(error)

#     except Exception as error:
#         show_api_error(error)


# # -------------------------- ADMIN DASHBOARD --------------------------

# elif page == "Admin Dashboard":
#     st.title("Admin dashboard")
#     st.write("Manage journey occupancy and bus alteration operations.")

#     if not st.session_state.admin_logged_in:
#         st.subheader("Admin login")

#         with st.form("admin_login_form"):
#             admin_name = st.text_input("Admin username")
#             password = st.text_input("Password", type="password")
#             login_submitted = st.form_submit_button("Login", type="primary")

#         if login_submitted:
#             try:
#                 result = response_data(
#                     api_post(
#                         "/api/admin/login",
#                         {
#                             "admin_name": admin_name,
#                             "password": password,
#                         },
#                         admin=True,
#                     )
#                 )
#                 st.session_state.admin_logged_in = True
#                 st.session_state.admin_name = result.get("admin_name", admin_name)
#                 st.success(result.get("message", "Login successful."))
#                 st.rerun()
#             except Exception as error:
#                 show_api_error(error)

#     else:
#         st.success(f"Logged in as {st.session_state.admin_name}")

#         if st.button("Admin logout"):
#             try:
#                 response_data(
#                     api_post("/api/admin/logout", {}, admin=True)
#                 )
#             except Exception:
#                 # Clear local state even if the server session has expired.
#                 pass

#             st.session_state.admin_logged_in = False
#             st.session_state.admin_name = None
#             st.session_state.api_session = requests.Session()
#             st.rerun()

#         st.divider()

#         # Journey occupancy
#         st.subheader("Journey occupancy")
#         try:
#             occupancy_data = response_data(
#                 api_get("/api/admin/journeys/occupancy", admin=True)
#             )
#             journeys = occupancy_data.get("journeys", [])

#             if journeys:
#                 occupancy_frame = pd.DataFrame(journeys)
#                 st.dataframe(
#                     occupancy_frame,
#                     use_container_width=True,
#                     hide_index=True,
#                 )

#                 avg_load = (
#                     sum(j.get("load_factor", 0) for j in journeys)
#                     / len(journeys)
#                 ) * 100

#                 m1, m2 = st.columns(2)
#                 m1.metric("Scheduled journeys", len(journeys))
#                 m2.metric("Average journey load", f"{avg_load:.1f}%")

#                 st.caption(
#                     "The backend validates whether a source journey is below "
#                     "20% occupancy before allowing a merge."
#                 )
#             else:
#                 st.info("No scheduled journeys found.")

#         except Exception as error:
#             show_api_error(error)

#         st.divider()

#         # Merge journeys
#         st.subheader("Merge journeys")
#         st.write(
#             "Choose a low-occupancy source journey and a compatible target "
#             "journey. The backend performs the validation and transfer."
#         )

#         if "journeys" in locals() and journeys:
#             journey_labels = {
#                 (
#                     f"Journey {j['journey_id']} | {j['source']} → "
#                     f"{j['destination']} | Load {j['load_percentage']}%"
#                 ): j
#                 for j in journeys
#             }

#             merge_col1, merge_col2 = st.columns(2)
#             source_label = merge_col1.selectbox(
#                 "Source journey",
#                 list(journey_labels.keys()),
#                 key="merge_source",
#             )
#             target_choices = [
#                 label for label, item in journey_labels.items()
#                 if item["journey_id"] != journey_labels[source_label]["journey_id"]
#             ]

#             if target_choices:
#                 target_label = merge_col2.selectbox(
#                     "Target journey",
#                     target_choices,
#                     key="merge_target",
#                 )

#                 if st.button("Merge selected journeys"):
#                     try:
#                         result = response_data(
#                             api_post(
#                                 "/api/admin/merge-journeys",
#                                 {
#                                     "source_journey_id": int(
#                                         journey_labels[source_label]["journey_id"]
#                                     ),
#                                     "target_journey_id": int(
#                                         journey_labels[target_label]["journey_id"]
#                                     ),
#                                 },
#                                 admin=True,
#                             )
#                         )
#                         st.success("Journey merge completed.")
#                         st.json(result)
#                         st.rerun()
#                     except Exception as error:
#                         show_api_error(error)
#             else:
#                 st.info("At least two scheduled journeys are required.")

#         st.divider()

#         # Operation history
#         st.subheader("Bus operation history")
#         try:
#             operation_data = response_data(
#                 api_get("/api/admin/operations", admin=True)
#             )
#             operations = operation_data.get("operations", [])

#             if operations:
#                 st.dataframe(
#                     pd.DataFrame(operations),
#                     use_container_width=True,
#                     hide_index=True,
#                 )
#             else:
#                 st.info("No admin operations have been recorded yet.")
#         except Exception as error:
#             show_api_error(error)

#         # Allocation history endpoint in the current backend is not protected
#         # by admin_required, according to the supplied backend source.
#         st.divider()
#         st.subheader("Dynamic bus allocation history")
#         try:
#             allocation_data = response_data(
#                 api_get("/api/admin/allocations")
#             )
#             allocations = allocation_data.get("allocations", [])

#             if allocations:
#                 st.dataframe(
#                     pd.DataFrame(allocations),
#                     use_container_width=True,
#                     hide_index=True,
#                 )
#             else:
#                 st.info("No dynamic bus allocations recorded yet.")
#         except Exception as error:
#             show_api_error(error)


# # -------------------------- FOOTER --------------------------

# st.divider()
# st.caption(
#     "BusFlow academic demonstration | Streamlit frontend communicates "
#     "with Flask REST APIs; PostgreSQL remains managed by the backend."
# )
import uuid,time
from datetime import date, datetime
import requests
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="BusFlow | Bus Ticket Booking",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="expanded",
)

DEFAULT_API_URL = "http://127.0.0.1:5000"


def initialise_state():
    defaults = {
        "api_url": DEFAULT_API_URL,
        "customer_session": requests.Session(),
        "user_logged_in": False,
        "user_id": None,
        "user_name": None,
        "visitor_registered": False,
        "visitor_session_id": str(uuid.uuid4()),
        "selected_journey": None,
        "active_holds": None,
        "admin_logged_in": False,
        "admin_name": None,
        "api_session": requests.Session(),
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


initialise_state()


# -------------------------- API HELPERS --------------------------

def api_url(path):
    return st.session_state.api_url.rstrip("/") + path


def api_get(path, params=None, admin=False, customer=False):
    if admin:
        client = st.session_state.api_session
    elif customer:
        client = st.session_state.customer_session
    else:
        client = requests
    return client.get(api_url(path), params=params, timeout=15)


def api_post(path, payload=None, admin=False, customer=False):
    if admin:
        client = st.session_state.api_session
    elif customer:
        client = st.session_state.customer_session
    else:
        client = requests
    return client.post(api_url(path), json=payload or {}, timeout=20)


def response_data(response):
    try:
        data = response.json()
    except ValueError:
        data = {"error": response.text or "The server returned an invalid response."}

    if not response.ok:
        message = data.get("error") or data.get("message") or response.reason
        raise RuntimeError(f"HTTP {response.status_code}: {message}")

    return data


def show_api_error(error):
    st.error(str(error))


# def register_visitor_once():
#     if st.session_state.visitor_registered:
#         return

#     try:
#         response = api_post(
#             "/api/visitors",
#             {"session_id": st.session_state.visitor_session_id},
#         )
#         response_data(response)
#         st.session_state.visitor_registered = True
#     except requests.RequestException:
#         # The app can still be opened if the backend is temporarily unavailable.
#         pass
#     except RuntimeError:
#         pass
def register_visitor_once():

    if st.session_state.get("visitor_registered", False):
        return

    try:
        response = api_post(
            "/api/visitors",
            {
                "session_id": st.session_state["visitor_session_id"]
            },
        )

        response_data(response)
        st.session_state["visitor_registered"] = True

    except requests.RequestException as error:
        st.warning(f"Visitor registration failed: {error}")

    except RuntimeError as error:
        st.warning(f"Visitor registration failed: {error}")

register_visitor_once()


# -------------------------- STYLE --------------------------

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
    .hero {
        padding: 1.4rem 1.6rem;
        border-radius: 16px;
        background: linear-gradient(115deg, #102a43, #176b87);
        color: white;
        margin-bottom: 1.2rem;
    }
    .hero h1 {color: white; margin-bottom: 0.25rem;}
    .hero p {color: #e4f1f7; margin-bottom: 0;}
    div[data-testid="stMetric"] {
        background: #f3f7fa;
        border: 1px solid #e1eaf0;
        padding: 12px;
        border-radius: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# -------------------------- SEAT MAP HELPERS --------------------------

MAX_SEATS_PER_BOOKING = 6   # UI limit only; the backend allows up to 40
SEATS_PER_ROW = 4           # 2 + aisle + 2 layout

st.markdown(
    """
    <style>
    /* ---------- bus body ---------- */
    .st-key-seatmap {
        max-width: 340px;
        margin: 0 auto;
        padding: 14px 18px 18px;
        background: linear-gradient(180deg, #f8fbfd 0%, #eaf2f7 100%);
        border: 2px solid #c3d4e0;
        border-radius: 44px 44px 18px 18px;
        box-shadow: 0 12px 32px rgba(16, 42, 67, 0.14);
    }
    .st-key-seatmap [data-testid="stVerticalBlock"] { gap: 0.45rem; }
    .st-key-seatmap [data-testid="stHorizontalBlock"] {
        gap: 0.45rem;
        flex-wrap: nowrap !important;          /* keep 2+2 layout on phones */
        align-items: center;
    }
    .st-key-seatmap [data-testid="stColumn"] {
        min-width: 0 !important;
        flex: 1 1 0 !important;
    }

    .bus-front {
        display: flex; justify-content: space-between; align-items: center;
        padding: 4px 6px 12px; margin-bottom: 6px;
        border-bottom: 2px dashed #c3d4e0;
        font-size: 0.78rem; font-weight: 600; color: #52708a;
        letter-spacing: 0.04em; text-transform: uppercase;
    }
    .bus-front .wheel { font-size: 1.5rem; line-height: 1; }
    .bus-rear {
        text-align: center; margin-top: 8px; padding-top: 8px;
        border-top: 2px dashed #c3d4e0;
        font-size: 0.7rem; font-weight: 600; color: #8aa0b2;
        letter-spacing: 0.18em; text-transform: uppercase;
    }
    .row-no {
        text-align: center; font-size: 0.68rem; font-weight: 600;
        color: #9db1c1;
    }

    /* ---------- seats ---------- */
    [class*="st-key-seat_"],
    [class*="st-key-seat_"] button { width: 100%; }

    [class*="st-key-seat_"] button {
        height: 46px; min-height: 46px; padding: 0;
        border-radius: 12px 12px 6px 6px;
        border: 2px solid #9ec5d6;
        border-bottom-width: 5px;               /* seat-cushion look */
        background: #e8f6fb;
        color: #0f4c5c;
        transition: transform .12s ease, box-shadow .12s ease, background .12s;
    }
    [class*="st-key-seat_"] button p {
        color: inherit; font-weight: 700; font-size: 0.9rem; margin: 0;
    }
    [class*="st-key-seat_available_"] button:hover {
        transform: translateY(-2px);
        background: #d3eef7; border-color: #4aa3c2;
        box-shadow: 0 6px 12px rgba(23, 107, 135, 0.25);
    }
    [class*="st-key-seat_selected_"] button {
        background: #16a34a; border-color: #0f7a37; color: #ffffff;
        box-shadow: 0 6px 14px rgba(22, 163, 74, 0.35);
    }
    [class*="st-key-seat_selected_"] button:hover {
        background: #15803d; border-color: #0f7a37; color: #ffffff;
    }
    [class*="st-key-seat_held_"] button:disabled {
        background: #fef3c7; border-color: #f2b84b; color: #92400e;
    }
    [class*="st-key-seat_booked_"] button:disabled {
        background: #e2e8f0; border-color: #cbd5e1; color: #94a3b8;
    }
    [class*="st-key-seat_blocked_"] button:disabled {
        background: repeating-linear-gradient(
            45deg, #f1f5f9, #f1f5f9 6px, #e2e8f0 6px, #e2e8f0 12px);
        border-color: #cbd5e1; color: #94a3b8;
    }
    [class*="st-key-seat_"] button:disabled {
        opacity: 1; cursor: not-allowed;
    }

    /* ---------- legend + selection panel ---------- */
    .legend { display: flex; flex-wrap: wrap; gap: 8px 16px; margin: 4px 0 14px; }
    .legend span { display: inline-flex; align-items: center; gap: 6px;
                   font-size: 0.82rem; color: #475569; }
    .legend i { width: 16px; height: 16px; border-radius: 5px 5px 3px 3px;
                border: 2px solid; border-bottom-width: 3px; display: inline-block; }
    .lg-available { background:#e8f6fb; border-color:#9ec5d6; }
    .lg-selected  { background:#16a34a; border-color:#0f7a37; }
    .lg-held      { background:#fef3c7; border-color:#f2b84b; }
    .lg-booked    { background:#e2e8f0; border-color:#cbd5e1; }

    .pick-card {
        padding: 16px 18px; border-radius: 16px;
        background: #ffffff; border: 1px solid #e1eaf0;
        box-shadow: 0 4px 16px rgba(16, 42, 67, 0.06);
        margin-bottom: 12px;
    }
    .pick-card h4 { margin: 0 0 4px; font-size: 1rem; color: #102a43; }
    .pick-card .sub { font-size: 0.82rem; color: #64748b; margin-bottom: 10px; }
    .chip {
        display: inline-block; margin: 0 6px 6px 0; padding: 4px 12px;
        border-radius: 999px; font-weight: 700; font-size: 0.85rem;
        background: #dcfce7; color: #166534; border: 1px solid #86efac;
    }
    .empty-pick { color: #94a3b8; font-size: 0.9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


def seat_sort_key(seat):
    """Seat numbers arrive as text ('1','10','2'...), so sort numerically."""
    number = str(seat["seat_number"])
    return (0, int(number), "") if number.isdigit() else (1, 0, number)


# def load_seats(journey_id, force=False):
#     """Fetch seats once per journey and cache them in session state.

#     Streamlit reruns the script on every click. Without this cache each seat
#     click would hit the API again (and write a SEAT_AVAILABILITY_VIEWED log).
#     """
#     cache = st.session_state.setdefault("seat_cache", {})
#     if force or journey_id not in cache:
#         data = response_data(api_get(f"/api/journeys/{journey_id}/seats"))
#         cache[journey_id] = data.get("seats", [])
#     return cache[journey_id]
def load_seats(journey_id, force=False):
    """Fetch seats and handle journeys undergoing alteration."""

    cache = st.session_state.setdefault("seat_cache", {})

    if force or journey_id not in cache:

        response = api_get(
            f"/api/journeys/{journey_id}/seats"
        )

        if response.status_code == 409:
            data = response.json()

            if data.get("status") == "ALTERATION_IN_PROGRESS":

                st.warning(
                    "⚠️ Bus alteration in process. "
                    "Please wait while the admin completes the operation."
                )

                time.sleep(3)
                st.rerun()

            if data.get("status") == "MERGED":
                st.error(
                    "This journey has been merged. "
                    "Please search for available journeys again."
                )
                return []

        data = response_data(response)

        cache[journey_id] = data.get("seats", [])

    return cache[journey_id]


def invalidate_seats(journey_id):
    st.session_state.setdefault("seat_cache", {}).pop(journey_id, None)


def toggle_seat(sel_key, seat_id):
    chosen = list(st.session_state.get(sel_key, []))
    if seat_id in chosen:
        chosen.remove(seat_id)
    elif len(chosen) >= MAX_SEATS_PER_BOOKING:
        st.toast(f"You can select up to {MAX_SEATS_PER_BOOKING} seats.", icon="⚠️")
    else:
        chosen.append(seat_id)
    st.session_state[sel_key] = chosen


def render_seat_map(seats, journey_id, sel_key):
    """Draw the bus as a grid of clickable seat boxes. Returns selected ids."""
    seats = sorted(seats, key=seat_sort_key)
    available_ids = {s["seat_id"] for s in seats if s["status"] == "AVAILABLE"}

    # Drop selections that were taken by someone else since the last refresh.
    chosen = [i for i in st.session_state.get(sel_key, []) if i in available_ids]
    st.session_state[sel_key] = chosen

    state_names = {"AVAILABLE": "available", "HELD": "held", "BOOKED": "booked"}

    with st.container(key="seatmap"):
        st.markdown(
            '<div class="bus-front"><span>Entry</span>'
            '<span>Driver <span class="wheel">🛞</span></span></div>',
            unsafe_allow_html=True,
        )

        for start in range(0, len(seats), SEATS_PER_ROW):
            row_seats = seats[start:start + SEATS_PER_ROW]
            cols = st.columns([1, 1, 0.55, 1, 1])
            slots = [cols[0], cols[1], cols[3], cols[4]]   # cols[2] = aisle
            cols[2].markdown(
                f'<div class="row-no">{start // SEATS_PER_ROW + 1}</div>',
                unsafe_allow_html=True,
            )

            for position, (slot, seat) in enumerate(zip(slots, row_seats)):
                seat_id = seat["seat_id"]
                if seat_id in chosen:
                    state = "selected"
                else:
                    state = state_names.get(seat["status"], "blocked")

                where = "Window" if position in (0, 3) else "Aisle"
                tips = {
                    "available": f"Seat {seat['seat_number']} · {where} · click to select",
                    "selected": f"Seat {seat['seat_number']} · {where} · click to unselect",
                    "held": f"Seat {seat['seat_number']} · temporarily held",
                    "booked": f"Seat {seat['seat_number']} · already booked",
                    "blocked": f"Seat {seat['seat_number']} · out of service",
                }
                interactive = state in ("available", "selected")

                slot.button(
                    str(seat["seat_number"]),
                    key=f"seat_{state}_{journey_id}_{seat_id}",
                    help=tips[state],
                    disabled=not interactive,
                    on_click=toggle_seat if interactive else None,
                    args=(sel_key, seat_id) if interactive else None,
                )

        st.markdown('<div class="bus-rear">Rear</div>', unsafe_allow_html=True)

    return chosen



# -------------------------- SIDEBAR --------------------------

with st.sidebar:
    st.title("🚌 BusFlow")
    st.caption("Smart Bus Ticket Booking System")

    st.text_input(
        "Flask API URL",
        key="api_url",
        help="Keep the Flask backend running while using this frontend.",
    )

    page = st.radio(
        "Navigation",
        [
            "Home",
            "Search Buses & Book",
            "My Bookings",
            "Customer Login / Register",
            "Admin Dashboard",
        ],
    )

    st.divider()
    if st.session_state.user_logged_in:
        st.success(f"Customer: {st.session_state.user_name}")
    else:
        st.caption("Customer: Not logged in")

    st.caption("Frontend: Streamlit")
    st.caption("Backend: Flask REST API")
    st.caption("Database: PostgreSQL")


# -------------------------- HOME --------------------------

if page == "Home":
    st.markdown(
        """
        <div class="hero">
            <h1>Welcome to BusFlow</h1>
            <p>Plan your journey, select your seats and manage your bookings.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns([2, 1])

    with left:
        st.subheader("Your journey, made simpler")
        st.write(
            "Search scheduled buses, check live seat availability, "
            "hold seats temporarily and confirm your booking."
        )
        st.info(
            "Seat holds are temporary. Your backend currently reserves "
            "held seats for five minutes."
        )

    with right:
        st.subheader("Visitor statistics")
        try:
            stats = response_data(api_get("/api/visitors/count"))
            m1, m2 = st.columns(2)
            m1.metric("Unique visitors", stats.get("unique_visitors", 0))
            m2.metric("Total visits", stats.get("total_visits", 0))
        except Exception as error:
            show_api_error(error)

    st.divider()
    st.subheader("How booking works")
    c1, c2, c3 = st.columns(3)
    c1.markdown("### 1. Search\nEnter source, destination and travel date.")
    c2.markdown("### 2. Select seats\nChoose available seats and hold them.")
    c3.markdown("### 3. Confirm\nConfirm before the five-minute hold expires.")


# -------------------------- SEARCH AND BOOK --------------------------

elif page == "Search Buses & Book":
    st.title("Search buses")
    if not st.session_state.user_logged_in:
        st.warning("Please log in or register before booking seats.")
        st.info("Open Customer Login / Register from the sidebar.")
        st.stop()
    st.write("Find scheduled journeys and choose your seats.")

    with st.form("journey_search_form"):
        col1, col2, col3 = st.columns(3)
        source = col1.text_input("From", placeholder="Chennai")
        destination = col2.text_input("To", placeholder="Coimbatore")
        travel_date = col3.date_input("Travel date", value=date.today())

        submitted = st.form_submit_button("Search journeys", type="primary")

    if submitted:
        if not source.strip() or not destination.strip():
            st.warning("Please enter both source and destination.")
        else:
            try:
                data = response_data(
                    api_get(
                        "/api/journeys/search",
                        params={
                            "source": source.strip(),
                            "destination": destination.strip(),
                            "date": travel_date.isoformat(),
                        },
                    )
                )
                st.session_state.search_results = data.get("journeys", [])
                st.session_state.selected_journey = None
                st.session_state.active_holds = None
            except Exception as error:
                show_api_error(error)

    journeys = st.session_state.get("search_results", [])

    if journeys:
        st.success(f"Found {len(journeys)} journey(s).")

        journey_labels = {
            (
                f"Journey {j['journey_id']} | {j['bus_no']} | "
                f"{j['source']} → {j['destination']} | "
                f"{j['departure'][11:16]}"
            ): j
            for j in journeys
        }

        chosen_label = st.selectbox(
            "Select a journey",
            list(journey_labels.keys()),
        )
        chosen_journey = journey_labels[chosen_label]

        # if st.button("View seats", type="primary"):
        #     st.session_state.selected_journey = chosen_journey
        #     st.session_state.active_holds = None
        #     invalidate_seats(chosen_journey["journey_id"])
        #     st.rerun()

        if st.button("View seats", type="primary"):
            st.session_state.selected_journey = chosen_journey

            # Do not clear active_holds here.
            # Preserve the customer's existing hold information.

            invalidate_seats(chosen_journey["journey_id"])
            st.rerun()

    elif "search_results" in st.session_state:
        st.info("No scheduled journeys were found for this search.")

    selected = st.session_state.get("selected_journey")

    if selected:
        st.divider()
        st.subheader(
            f"{selected['source']} → {selected['destination']}"
        )
        st.caption(
            f"Journey ID: {selected['journey_id']} | "
            f"Bus: {selected['bus_no']} | "
            f"Departure: {selected['departure']} | "
            f"Arrival: {selected['arrival']}"
        )

        try:
            journey_id = selected["journey_id"]
            seats = load_seats(journey_id)

            status_counts = {}
            for seat in seats:
                status_counts[seat["status"]] = (
                    status_counts.get(seat["status"], 0) + 1
                )

            metrics = st.columns(4)
            metrics[0].metric("Total seats", len(seats))
            metrics[1].metric("Available", status_counts.get("AVAILABLE", 0))
            metrics[2].metric("Held", status_counts.get("HELD", 0))
            metrics[3].metric("Booked", status_counts.get("BOOKED", 0))

            sel_key = f"selected_seats_{journey_id}"
            seat_label = {s["seat_id"]: s["seat_number"] for s in seats}

            map_col, panel_col = st.columns([1.1, 1], gap="large")

            with map_col:
                chosen = render_seat_map(seats, journey_id, sel_key)

            with panel_col:
                st.markdown(
                    """
                    <div class="legend">
                        <span><i class="lg-available"></i>Available</span>
                        <span><i class="lg-selected"></i>Selected</span>
                        <span><i class="lg-held"></i>Held</span>
                        <span><i class="lg-booked"></i>Booked</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                if chosen:
                    chips = "".join(
                        f'<span class="chip">{seat_label[i]}</span>'
                        for i in chosen
                    )
                    body = chips
                else:
                    body = (
                        '<span class="empty-pick">'
                        "Tap a seat on the bus to select it.</span>"
                    )
                st.markdown(
                    f"""
                    <div class="pick-card">
                        <h4>Your selection ({len(chosen)}/{MAX_SEATS_PER_BOOKING})</h4>
                        <div class="sub">Window seats are the outer columns.</div>
                        {body}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                if st.button(
                    "Hold selected seats for 5 minutes",
                    type="primary",
                    disabled=not chosen,
                ):
                    try:
                        hold_data = response_data(
                            api_post(
                                "/api/seat-holds",
                                {
                                    "journey_id": int(journey_id),
                                    "seat_id": chosen,
                                },
                                customer=True,
                            )
                        )
                        st.session_state.active_holds = {
                            "journey_id": journey_id,
                            "user_id": st.session_state.user_id,
                            "holds": hold_data.get("holds", []),
                        }
                        st.session_state[sel_key] = []
                        invalidate_seats(journey_id)
                        st.success(hold_data.get("message", "Seats held."))
                        st.rerun()
                    except Exception as error:
                        invalidate_seats(journey_id)   # map may be stale
                        show_api_error(error)

                st.button(
                    "🔄 Refresh seat availability",
                    on_click=invalidate_seats,
                    args=(journey_id,),
                )

                with st.expander("View seats as a table"):
                    st.dataframe(
                        pd.DataFrame(
                            [
                                {
                                    "Seat": s["seat_number"],
                                    "Type": s.get("seat_type", "Standard"),
                                    "Status": s["status"],
                                }
                                for s in sorted(seats, key=seat_sort_key)
                            ]
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )

            active_holds = st.session_state.get("active_holds")
            if (
                active_holds
                and active_holds["journey_id"] == selected["journey_id"]
                and active_holds["user_id"] == st.session_state.user_id
            ):
                st.divider()
                st.subheader("Your active seat hold")
                st.warning(
                    "Your seats are temporarily held. Confirm before the "
                    "five-minute expiry time."
                )

                hold_rows = active_holds["holds"]
                st.dataframe(
                    pd.DataFrame(hold_rows),
                    use_container_width=True,
                    hide_index=True,
                )

                if st.button("Confirm booking", type="primary"):
                    try:
                        confirmation = response_data(
                            api_post(
                                "/api/bookings",
                                {
                                    "journey_id": int(selected["journey_id"]),
                                    "hold_ids": [
                                        int(item["hold_id"])
                                        for item in hold_rows
                                    ],
                                },
                                customer=True,
                            )
                        )
                        st.success(confirmation.get("message", "Booking confirmed!"))
                        st.json(confirmation)
                        st.session_state.active_holds = None
                        st.session_state.search_results = []
                        invalidate_seats(selected["journey_id"])
                    except Exception as error:
                        show_api_error(error)

        except Exception as error:
            show_api_error(error)


# -------------------------- BOOKING HISTORY --------------------------

elif page == "My Bookings":
    st.title("My bookings")
    if not st.session_state.user_logged_in:
        st.warning("Please log in to view your bookings.")
        st.stop()

    user_id = int(st.session_state.user_id)
    st.caption(f"Showing booking history for {st.session_state.user_name}.")

    if st.button("Refresh booking history"):
        st.rerun()

    try:
        data = response_data(api_get(f"/api/users/{user_id}/bookings", customer=True))
        bookings = data.get("bookings", [])

        st.metric("Total bookings", data.get("total_bookings", len(bookings)))

        if not bookings:
            st.info("No bookings found for this customer.")
        else:
            frame = pd.DataFrame(bookings)
            st.dataframe(frame, use_container_width=True, hide_index=True)

            cancellable = [
                booking for booking in bookings
                if booking.get("booking_status") == "CONFIRMED"
            ]

            if cancellable:
                st.subheader("Cancel a ticket")
                booking_options = {
                    (
                        f"Booking {b['booking_id']} | "
                        f"{b['source']} → {b['destination']} | "
                        f"Seat {b['seat_number']}"
                    ): b
                    for b in cancellable
                }

                selected_booking_label = st.selectbox(
                    "Select confirmed booking",
                    list(booking_options.keys()),
                )

                if st.button("Cancel selected ticket"):
                    booking = booking_options[selected_booking_label]
                    try:
                        result = response_data(
                            api_post(
                                f"/api/bookings/{booking['booking_id']}/cancel",
                                {},
                                customer=True,
                            )
                        )
                        st.success(result.get("message", "Ticket cancelled."))
                        st.json(result)
                        st.rerun()
                    except Exception as error:
                        show_api_error(error)

    except Exception as error:
        show_api_error(error)


# -------------------------- CUSTOMER AUTHENTICATION --------------------------

elif page == "Customer Login / Register":
    st.title("Customer account")
    if st.session_state.user_logged_in:
        st.success(f"You are logged in as {st.session_state.user_name}.")
        if st.button("Customer logout"):
            try:
                response_data(api_post("/api/auth/logout", {}, customer=True))
            except Exception as error:
                show_api_error(error)
            st.session_state.customer_session = requests.Session()
            st.session_state.user_logged_in = False
            st.session_state.user_id = None
            st.session_state.user_name = None
            st.session_state.active_holds = None
            st.rerun()
    else:
        login_tab, register_tab = st.tabs(["Login", "Register"])
        with login_tab:
            with st.form("customer_login_form"):
                email = st.text_input("Email address", key="customer_login_email")
                password = st.text_input("Password", type="password", key="customer_login_password")
                login_submitted = st.form_submit_button("Login", type="primary")
            if login_submitted:
                try:
                    result = response_data(api_post(
                        "/api/auth/login", {"email": email, "password": password}, customer=True
                    ))
                    user = result["user"]
                    st.session_state.user_logged_in = True
                    st.session_state.user_id = user["user_id"]
                    st.session_state.user_name = user["user_name"]
                    st.success(result.get("message", "Login successful"))
                    st.rerun()
                except Exception as error:
                    show_api_error(error)

        with register_tab:
            with st.form("customer_register_form"):
                name = st.text_input("Full name", key="customer_register_name")
                reg_email = st.text_input("Email address", key="customer_register_email")
                reg_password = st.text_input("Password (minimum 8 characters)", type="password", key="customer_register_password")
                confirm_password = st.text_input("Confirm password", type="password", key="customer_register_confirm")
                register_submitted = st.form_submit_button("Create account", type="primary")
            if register_submitted:
                if reg_password != confirm_password:
                    st.error("The passwords do not match.")
                else:
                    try:
                        result = response_data(api_post(
                            "/api/auth/register",
                            {"user_name": name, "email": reg_email, "password": reg_password},
                            customer=True,
                        ))
                        st.success(result.get("message", "Account created. Please log in."))
                    except Exception as error:
                        show_api_error(error)


# -------------------------- ADMIN DASHBOARD --------------------------

elif page == "Admin Dashboard":
    st.title("Admin dashboard")
    st.write("Manage journey occupancy and bus alteration operations.")

    if not st.session_state.admin_logged_in:
        st.subheader("Admin login")

        with st.form("admin_login_form"):
            admin_name = st.text_input("Admin username")
            password = st.text_input("Password", type="password")
            login_submitted = st.form_submit_button("Login", type="primary")

        if login_submitted:
            try:
                result = response_data(
                    api_post(
                        "/api/admin/login",
                        {
                            "admin_name": admin_name,
                            "password": password,
                        },
                        admin=True,
                    )
                )
                st.session_state.admin_logged_in = True
                st.session_state.admin_name = result.get("admin_name", admin_name)
                st.success(result.get("message", "Login successful."))
                st.rerun()
            except Exception as error:
                show_api_error(error)

    else:
        st.success(f"Logged in as {st.session_state.admin_name}")

        if st.button("Admin logout"):
            try:
                response_data(
                    api_post("/api/admin/logout", {}, admin=True)
                )
            except Exception:
                # Clear local state even if the server session has expired.
                pass

            st.session_state.admin_logged_in = False
            st.session_state.admin_name = None
            st.session_state.api_session = requests.Session()
            st.rerun()

        st.divider()

        # Add Bus
        st.subheader("Add a new bus")
        st.caption("A new active bus and its seats will be created. The fleet limit is enforced by the backend.")
        with st.form("admin_add_bus_form"):
            new_bus_capacity = st.number_input("Seat capacity", min_value=1, max_value=100, value=40, step=1)
            new_bus_number = st.text_input("Bus number (leave blank for automatic number)", placeholder="e.g. BUS-011")
            add_bus_submitted = st.form_submit_button("Add bus", type="primary")
        if add_bus_submitted:
            try:
                result = response_data(api_post(
                    "/api/admin/buses",
                    {"capacity": int(new_bus_capacity), "bus_no": new_bus_number.strip()},
                    admin=True,
                ))
                st.success(result.get("message", "Bus added successfully"))
                st.json(result)
                st.rerun()
            except Exception as error:
                show_api_error(error)

        st.divider()

        # Schedule a journey on an existing bus
        st.subheader("Schedule a new journey")
        try:
            available_buses = response_data(api_get("/api/buses"))
            available_routes = response_data(api_get("/api/routes"))
            active_buses = [b for b in available_buses if b.get("bus_status") == "ACTIVE"]
            if not active_buses or not available_routes:
                st.info("Add an active bus and create at least one route before scheduling a journey.")
            else:
                bus_options = {f"{b['bus_no']} (ID {b['bus_id']})": b for b in active_buses}
                route_options = {f"{r['source']} → {r['destination']} (ID {r['route_id']})": r for r in available_routes}
                with st.form("admin_schedule_journey_form"):
                    selected_bus_label = st.selectbox("Bus", list(bus_options.keys()))
                    selected_route_label = st.selectbox("Route", list(route_options.keys()))
                    journey_date = st.date_input("Departure date", value=date.today(), key="admin_journey_date")
                    departure_time = st.time_input("Departure time", key="admin_departure_time")
                    arrival_date = st.date_input("Arrival date", value=date.today(), key="admin_arrival_date")
                    arrival_time = st.time_input("Arrival time", key="admin_arrival_time")
                    schedule_submitted = st.form_submit_button("Schedule journey", type="primary")
                if schedule_submitted:
                    departure_dt = datetime.combine(journey_date, departure_time).astimezone()
                    arrival_dt = datetime.combine(arrival_date, arrival_time).astimezone()
                    if arrival_dt <= departure_dt:
                        st.error("Arrival date and time must be after departure date and time.")
                    else:
                        try:
                            scheduled = response_data(api_post(
                                "/api/journeys",
                                {"bus_id": int(bus_options[selected_bus_label]["bus_id"]),
                                 "route_id": int(route_options[selected_route_label]["route_id"]),
                                 "dept_time": departure_dt.isoformat(),
                                 "arrival_time": arrival_dt.isoformat()},
                                admin=True,
                            ))
                            st.success(scheduled.get("message", "Journey scheduled."))
                            st.json(scheduled)
                            st.rerun()
                        except Exception as error:
                            show_api_error(error)
        except Exception as error:
            show_api_error(error)

        st.divider()

        # Journey occupancy
        st.subheader("Journey occupancy")
        try:
            occupancy_data = response_data(
                api_get("/api/admin/journeys/occupancy", admin=True)
            )
            journeys = occupancy_data.get("journeys", [])

            if journeys:
                occupancy_frame = pd.DataFrame(journeys)
                st.dataframe(
                    occupancy_frame,
                    use_container_width=True,
                    hide_index=True,
                )

                avg_load = (
                    sum(j.get("load_factor", 0) for j in journeys)
                    / len(journeys)
                ) * 100

                m1, m2 = st.columns(2)
                m1.metric("Scheduled journeys", len(journeys))
                m2.metric("Average journey load", f"{avg_load:.1f}%")

                st.caption(
                    "The backend validates whether a source journey is below "
                    "20% occupancy before allowing a merge."
                )
            else:
                st.info("No scheduled journeys found.")

        except Exception as error:
            show_api_error(error)

        st.divider()

        # Merge journeys
        st.subheader("Merge journeys")
        st.write(
            "Choose a low-occupancy source journey and a compatible target "
            "journey. The backend performs the validation and transfer."
        )

        if "journeys" in locals() and journeys:
            journey_labels = {
                (
                    f"Journey {j['journey_id']} | {j['source']} → "
                    f"{j['destination']} | Load {j['load_percentage']}%"
                ): j
                for j in journeys
            }

            merge_col1, merge_col2 = st.columns(2)
            source_label = merge_col1.selectbox(
                "Source journey",
                list(journey_labels.keys()),
                key="merge_source",
            )
            target_choices = [
                label for label, item in journey_labels.items()
                if item["journey_id"] != journey_labels[source_label]["journey_id"]
            ]

            if target_choices:
                target_label = merge_col2.selectbox(
                    "Target journey",
                    target_choices,
                    key="merge_target",
                )

                if st.button("Merge selected journeys"):
                    try:
                        result = response_data(
                            api_post(
                                "/api/admin/merge-journeys",
                                {
                                    "source_journey_id": int(
                                        journey_labels[source_label]["journey_id"]
                                    ),
                                    "target_journey_id": int(
                                        journey_labels[target_label]["journey_id"]
                                    ),
                                },
                                admin=True,
                            )
                        )
                        st.success("Journey merge completed.")
                        st.json(result)
                        st.rerun()
                    except Exception as error:
                        show_api_error(error)
            else:
                st.info("At least two scheduled journeys are required.")

        st.divider()

        # Operation history
        st.subheader("Bus operation history")
        try:
            operation_data = response_data(
                api_get("/api/admin/operations", admin=True)
            )
            operations = operation_data.get("operations", [])

            if operations:
                st.dataframe(
                    pd.DataFrame(operations),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("No admin operations have been recorded yet.")
        except Exception as error:
            show_api_error(error)

        st.divider()
        st.subheader("Dynamic bus allocation history")
        try:
            allocation_data = response_data(
                api_get("/api/admin/allocations", admin=True)
            )
            allocations = allocation_data.get("allocations", [])

            if allocations:
                st.dataframe(
                    pd.DataFrame(allocations),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("No dynamic bus allocations recorded yet.")
        except Exception as error:
            show_api_error(error)


# -------------------------- FOOTER --------------------------

st.divider()
st.caption(
    "BusFlow academic demonstration | Streamlit frontend communicates "
    "with Flask REST APIs; PostgreSQL remains managed by the backend."
)