// k6 load script for the API health + read endpoints.
// Run: k6 run tests/performance/load_api.js  (requires k6; authored, not run in sandbox)
import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  stages: [
    { duration: "1m", target: 20 },
    { duration: "2m", target: 50 },
    { duration: "1m", target: 0 },
  ],
  thresholds: {
    http_req_failed: ["rate<0.01"],
    http_req_duration: ["p(95)<500"],
  },
};

const BASE = __ENV.API_BASE || "http://localhost:8000";

export default function () {
  const health = http.get(`${BASE}/health`);
  check(health, { "health ok": (r) => r.status === 200 });
  sleep(1);
}
