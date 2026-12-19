import Summary from './Summary'
import './global.css'
import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Link,
  useNavigate,
  useLocation,
} from "react-router-dom";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import {
  Droplet,
  ArrowRight,
  MapPin,
  Bell,
  HeartHandshake,
  ShieldCheck,
} from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import axios from "axios";
import { motion } from "framer-motion";
import styles from "./style.module.css";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
const client = new QueryClient(),
  api = axios.create({
    baseURL: "/api/v1/",
    xsrfCookieName: "csrftoken",
    xsrfHeaderName: "X-CSRFToken",
  });
let token, refreshing;
api.interceptors.request.use((c) => {
  if (token) c.headers.Authorization = "Bearer " + token;
  return c;
});
function refresh() {
  return (refreshing ??= api
    .post("auth/refresh/")
    .then((r) => (token = r.data.access))
    .finally(() => (refreshing = null)));
}
api.interceptors.response.use(
  (r) => r,
  async (e) => {
    if (
      e.response?.status === 401 &&
      !e.config.url.startsWith("auth/") &&
      !e.config.retry
    ) {
      await refresh();
      return api({ ...e.config, retry: true });
    }
    throw e;
  },
);
const groups = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"];
const options = {
  group: groups,
  component: ["Whole blood", "Platelets", "Plasma", "Red cells"],
  urgency: ["Standard", "Urgent", "Critical"],
};
function MapView({ setValue, initial }) {
  useEffect(() => {
    const pos = [initial.lat, initial.lon],
      map = L.map("map").setView(pos, 12);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "© OpenStreetMap contributors",
    }).addTo(map);
    const marker = L.circle(pos, { radius: 600, color: "#a62b39" }).addTo(map);
    map.on("click", ({ latlng: p }) => {
      marker.setLatLng(p);
      setValue("lat", p.lat.toFixed(3));
      setValue("lon", p.lng.toFixed(3));
    });
    return () => map.remove();
  }, []);
  return (
    <>
      <p>Select an approximate location or enter coordinates.</p>
      <div id="map" />
    </>
  );
}
function Form({ fields, initial = {}, submit, label }) {
  const {
    register,
    handleSubmit,
    setValue,
    formState: { isSubmitting },
  } = useForm({ defaultValues: initial });
  const [step, next] = useState(0);
  const pages = fields.split("|");
  return (
    <form
      onSubmit={handleSubmit((d) =>
        step < pages.length - 1 ? next(step + 1) : submit(d),
      )}
    >
      {pages[step].split(" ").map((f) => {
        let [key, type = "text"] = f.split(":");
        const props = {
          ...register(key),
          required: ![
            "last",
            "available",
            "alerts",
            "consent",
            "description",
          ].includes(key),
        };
        return (
          <label key={key}>
            {{
              group: "Blood group",
              last: "Last donation (optional)",
              birth: "Birth date",
              radius: "Travel radius (km)",
              reference: "Anonymous case reference",
              due: "Required by (local time)",
              consent: "I consent to data processing and matching",
              alerts: "Receive matching alerts",
              available: "Available to donate",
              password: "Password (12+ characters)",
              lat: "Latitude",
              lon: "Longitude",
            }[key] || key}
            {options[key] ? (
              <select {...props}>
                {options[key].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            ) : (
              <input {...props} type={type} step="any" />
            )}
          </label>
        );
      })}
      {pages[step].includes("lat:") && (
        <MapView setValue={setValue} initial={initial} />
      )}
      {step > 0 && (
        <button
          type="button"
          className="secondary"
          onClick={() => next(step - 1)}
        >
          Back
        </button>
      )}
      <button disabled={isSubmitting}>
        {step === pages.length - 1 ? label : "Continue"}{" "}
        <ArrowRight size={17} />
      </button>
    </form>
  );
}
const defaults = {
  lat: 17.385,
  lon: 78.487,
  city: "Hyderabad",
  state: "Telangana",
  radius: 25,
};
function App() {
  const go = useNavigate(),
    page = useLocation().pathname.slice(1);
  const [signed, set] = useState(null),
    [message, tell] = useState("");
  const pub = useQuery({
    queryKey: ["public"],
    queryFn: async () => (await api.get("public/")).data,
    refetchInterval: 30000,
  });
  useEffect(() => {
    if (pub.data && signed === null)
      refresh()
        .then(() => set(true))
        .catch(() => set(false));
  }, [!!pub.data]);
  const dash = useQuery({
    queryKey: ["dashboard"],
    enabled: !!signed,
    queryFn: async () => (await api.get("dashboard/")).data,
    refetchInterval: 15000,
  });
  useEffect(() => {
    if (!signed) return;
    let stopped = false,
      timer,
      ws;
    function connect() {
      ws = new WebSocket(
        (location.protocol === "https:" ? "wss" : "ws") +
          "://" +
          location.host +
          "/ws/",
      );
      ws.onopen = () => ws.send(token);
      ws.onmessage = () => dash.refetch();
      ws.onclose = () => {
        if (!stopped) timer = setTimeout(connect, 5000);
      };
    }
    connect();
    return () => {
      stopped = true;
      clearTimeout(timer);
      ws.close();
    };
  }, [signed]);
  useEffect(() => {
    tell("");
    window.scrollTo(0, 0);
  }, [page]);
  const d = dash.data;
  async function send(url, data = {}, dest = "dashboard") {
    try {
      tell("");
      const r = await api.post(url + "/", data);
      if (r.data.access) {
        token = r.data.access;
        set(true);
      }
      if (url === "auth/logout") {
        token = null;
        set(false);
        client.removeQueries({ queryKey: ["dashboard"] });
      }
      client.invalidateQueries();
      go("/" + dest);
    } catch (e) {
      tell(
        e.response
          ? JSON.stringify(e.response.data)
          : "Server unavailable. Try again.",
      );
      window.scrollTo(0, 0);
    }
  }
  const action = (n, name, data) => send("requests/" + n.id + "/" + name, data);
  function content() {
    if (pub.isError || (dash.isError && signed))
      return (
        <p>
          Connection failed.{" "}
          <button onClick={() => location.reload()}>Retry</button>
        </p>
      );
    if (!pub.data) return <p>Loading network…</p>;
    if (!page)
      return (
        <>
          <motion.section initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <div>
              <small>
                <MapPin size={16} /> HYDERABAD NETWORK
              </small>
              <h1>
                Connecting donors.
                <br />
                <i>Saving lives.</i>
              </h1>
              <p>
                Find nearby volunteers for a blood request or make yourself
                available to help your community.
              </p>
              <Link className="btn" to="/request">
                Request blood <ArrowRight size={18} />
              </Link>{" "}
              <Link className="secondary btn" to="/donor">
                Become a donor
              </Link>
            </div>
            <svg
              viewBox="0 0 400 360"
              aria-label="A blood drop above a bridge"
              role="img"
            >
              <circle cx="200" cy="180" r="170" fill="#dfe8e0" />
              <path
                fill="#a62b39"
                d="M200 31Q179 76 146 119A68 68 0 1 0 254 119Q221 76 200 31"
              />
              <path
                fill="none"
                stroke="white"
                strokeWidth="9"
                strokeLinecap="round"
                d="M159 153Q155 185 186 196"
              />
              {[0, 1, 2, 3, 4, 5].map((k) => (
                <path
                  key={k}
                  d={
                    "M20 " +
                    (215 + k * 12) +
                    " Q200 " +
                    (340 - k * 21) +
                    " 380 " +
                    (215 + k * 12)
                  }
                  fill="none"
                  stroke="#79212d"
                  strokeWidth="4"
                />
              ))}
            </svg>
          </motion.section>
          <aside>
            {Object.entries(pub.data.stats).map(([k, v]) => (
              <div key={k}>
                <strong>{v}</strong>{" "}
                {
                  {
                    requests: "Open requests",
                    confirmed: "Confirmed donations",
                    donors: "Available donors",
                  }[k]
                }
              </div>
            ))}
          </aside>
          <h2>Active requests</h2>
          <p>Urgency is reported by requesters. All cases are fictional.</p>
          {pub.data.cases.map((n, i) => (
            <Summary key={i} n={n} />
          ))}
          {!pub.data.cases.length && "No open requests."}
          <h2>How it works</h2>
          <p>
            <HeartHandshake /> Share an approximate location and your blood
            group. Review nearby matches and decide whether to commit.
            Coordinate directly with the hospital before travelling.
          </p>
        </>
      );
    const auth = {
      login: "Sign in",
      register: "Create account",
      "verify-email": "Verify email",
      "forgot-password": "Get reset code",
      "reset-password": "Set password",
    };
    if (signed === null) return "Checking session…";
    if (!signed) {
      const mode = auth[page] ? page : "login",
        code = ["verify-email", "reset-password"].includes(mode);
      return (
        <div className="panel">
          <h2>{auth[mode]}</h2>
          {code && <p>Enter the code from your email and a new password.</p>}
          <Form
            key={mode}
            fields={
              "email:email" +
              (code ? " code" : "") +
              (code || mode === "login" ? " password:password" : "")
            }
            label={auth[mode]}
            submit={(v) => {
              if (!z.email().safeParse(v.email).success)
                return tell("Invalid email");
              return send(
                "auth/" + mode,
                v,
                {
                  register: "verify-email",
                  "forgot-password": "reset-password",
                  login: auth[page] ? "dashboard" : page,
                }[mode] || "login",
              );
            }}
          />
          <p>
            <Link to="/register">Register</Link> ·{" "}
            <Link to="/forgot-password">Forgot password?</Link> ·{" "}
            <Link to="/login">Sign in</Link>
          </p>
        </div>
      );
    }
    if (!d) return "Loading activity…";
    if (page === "request")
      return (
        <>
          <h2>New blood request</h2>
          <p>
            Use fictional details only. Do not enter patient names or contact
            information.
          </p>
          <Form
            initial={defaults}
            fields="reference group component units:number urgency due:datetime-local hospital city state description lat:number lon:number"
            label="Submit request"
            submit={(v) =>
              send("requests", { ...v, due: new Date(v.due).toISOString() })
            }
          />
        </>
      );
    if (page === "donor")
      return (
        <>
          <h2>Donor profile</h2>
          <Form
            initial={d.profile || defaults}
            fields="name group birth:date last:date|city state postal radius:number lat:number lon:number|available:checkbox alerts:checkbox consent:checkbox"
            label="Save profile"
            submit={(v) =>
              send("donors/profile", { ...v, last: v.last || null })
            }
          />
        </>
      );
    if (page === "notifications")
      return (
        <>
          <h2>Notifications</h2>
          <button
            onClick={() => send("notifications/read-all", {}, "notifications")}
          >
            Mark all read
          </button>
          {d.notices.map((v, i) => (
            <p key={i}>
              {v.read ? "" : "● "}
              {v.message} · {new Date(v.created).toLocaleString()}
            </p>
          ))}
        </>
      );
    return (
      <>
        <h2>My dashboard</h2>
        <p>{d.email}</p>
        <Link className="btn" to="/request">
          Request blood
        </Link>{" "}
        <Link className="btn secondary" to="/donor">
          Donor profile
        </Link>
        {d.eligibility && (
          <p>
            Preliminary screening ·{" "}
            {d.eligibility.eligible
              ? "Available for matching"
              : d.eligibility.reasons.join(", ")}{" "}
            {d.eligibility.next_date}
          </p>
        )}
        <h2>Matches & donations</h2>
        {!d.matches.length && "No matches yet."}
        {d.matches.map((n) => (
          <div key={n.id}>
            <Summary n={n} />
            {n.status} {n.confirmed}
            {n.status === "Pending" &&
              ["Accept", "Decline"].map((response) => (
                <button
                  key={response}
                  onClick={() => action(n, "respond", { response })}
                >
                  {response}
                </button>
              ))}
            {n.status === "Accepted" && (
              <button onClick={() => action(n, "withdraw")}>Withdraw</button>
            )}
          </div>
        ))}
        <h2>My requests</h2>
        {!d.requests.length && "No requests yet."}
        {d.requests.map((n) => (
          <div key={n.id}>
            <Summary n={n} />
            <b>{n.status}</b> · {n.timeline.join(" → ")}
            {n.responses.map((m) => (
              <p key={m.id}>
                Response #{m.id} · {m.status}{" "}
                {m.status === "Accepted" && (
                  <button
                    onClick={() =>
                      confirm("Confirm a completed fictional donation?") &&
                      action(n, "confirm-donation", { match: m.id })
                    }
                  >
                    Confirm donation
                  </button>
                )}
              </p>
            ))}
            {["Matching", "Open", "Partial"].includes(n.status) && (
              <button
                onClick={() =>
                  confirm("Cancel this request?") && action(n, "cancel")
                }
              >
                Cancel
              </button>
            )}
          </div>
        ))}
      </>
    );
  }
  return (
    <>
      <div className="banner">
        Portfolio demo · Fictional data only · For emergencies contact local
        emergency services or a hospital.
      </div>
      <main className={styles.shell}>
        <header>
          <Link to="/" className="logo">
            <Droplet fill="#a62b39" />
            BloodBridge
          </Link>
          {signed ? (
            <>
              <Link to="/dashboard">Dashboard</Link>
              <Link aria-label="Notifications" to="/notifications">
                <Bell size={18} />
                {d?.notices.filter((n) => !n.read).length}
              </Link>
              <button
                className="secondary"
                onClick={() => send("auth/logout", {}, "")}
              >
                Sign out
              </button>
            </>
          ) : (
            <>
              <Link to="/login">Sign in</Link>
              <Link className="btn" to="/register">
                Register
              </Link>
            </>
          )}
        </header>
        {message && <p role="alert">{message}</p>}
        {content()}
        <footer>
          <ShieldCheck /> Demo screening uses an illustrative 90-day interval by
          default. Only qualified blood-bank staff can determine eligibility.
          BloodBridge does not replace medical care or emergency services.
        </footer>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);

