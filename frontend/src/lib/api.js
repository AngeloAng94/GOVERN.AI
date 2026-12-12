import axios from "axios";

// Base URL of the API.
// - Empty / unset: same origin ("/api"), e.g. behind nginx (docker-compose) or
//   the Render static-site rewrite. This keeps the session cookie first-party.
// - Local dev with `yarn start`: http://localhost:8001 (backend CORS_ORIGINS
//   must include http://localhost:3000).
const BACKEND_URL = (process.env.REACT_APP_BACKEND_URL || "").replace(/\/+$/, "");

export const API = `${BACKEND_URL}/api`;

// The session lives in an httpOnly cookie set by the backend: send it on
// every request (also cross-origin in local dev).
axios.defaults.withCredentials = true;
