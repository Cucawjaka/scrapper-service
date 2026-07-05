import http from "k6/http";
import exec from "k6/execution";
import { Counter, Trend } from "k6/metrics";

const BASE_URL = __ENV.BASE_URL || "http://application:8001";
const RESULT_FILE = __ENV.RESULT_FILE || "/results/result.json";

const CHAT_ID_START = Number(__ENV.LOAD_TEST_CHAT_ID_START || 1000000);
const CHATS_COUNT = Number(__ENV.LOAD_TEST_CHATS_COUNT || 1000);
const STAGE_S = Number(__ENV.STAGE_DURATION_S || 300);

const VUS = Number(__ENV.VUS || 8);

const RAMP_UP_S = 60;
const RAMP_UP_MS = RAMP_UP_S * 1000;
const STAGE_MS = STAGE_S * 1000;

const getLinksRequests = new Counter("get_links_requests");
const getLinks200 = new Counter("get_links_200");
const getLinks500 = new Counter("get_links_500");
const getLinks502Or504 = new Counter("get_links_502_or_504");
const getLinksOtherErrors = new Counter("get_links_other_errors");

const postLinksRequests = new Counter("post_links_requests");
const postLinks200 = new Counter("post_links_200");
const postLinks500 = new Counter("post_links_500");
const postLinks502Or504 = new Counter("post_links_502_or_504");
const postLinksOtherErrors = new Counter("post_links_other_errors");

const getLinksDuration = new Trend("get_links_duration", true);
const postLinksDuration = new Trend("post_links_duration", true);

export const options = {
  summaryTrendStats: ["avg", "med", "p(99)"],
  scenarios: {
    cache_benchmark: {
      executor: "ramping-vus",
      stages: [
        { duration: `${RAMP_UP_S}s`, target: VUS },
        { duration: `${STAGE_S}s`, target: VUS },
        { duration: "30s", target: 0 },
      ],
    },
  },
};

/**
 * @param {number} currentTime
 * @returns {boolean}
 */
function isMainStage(currentTime) {
  const now = currentTime - exec.scenario.startTime;

  return now >= RAMP_UP_MS && now < RAMP_UP_MS + STAGE_MS;
}

function randomChatId() {
  return CHAT_ID_START + Math.floor(Math.random() * CHATS_COUNT);
}

/**
 * @param {number} chatId
 * @returns {void}
 */
function getLinks(chatId) {
  const currentTime = Date.now();

  const response = http.get(`${BASE_URL}/links`, {
    headers: {
      "Tg-Chat-Id": String(chatId),
    },
  });

  if (!isMainStage(currentTime)) {
    return;
  }

  getLinksRequests.add(1);
  getLinksDuration.add(response.timings.duration);

  if (response.status === 200) {
    getLinks200.add(1);
  } else if (response.status === 500) {
    getLinks500.add(1);
  } else if (response.status === 502 || response.status === 504) {
    getLinks502Or504.add(1);
  } else {
    getLinksOtherErrors.add(1);
  }
}

/**
 * @param {number} chatId
 * @returns {void}
 */
function addAndDeleteLink(chatId) {
  const currentTime = Date.now();

  const link = `https://github.com/vu-${__VU}/iter-${__ITER}`;

  const params = {
    headers: {
      "Content-Type": "application/json",
      "Tg-Chat-Id": String(chatId),
    },
  };

  const addPayload = JSON.stringify({
    link: link,
    tags: ["test"],
    filters: [],
  });

  const addResponse = http.post(`${BASE_URL}/links`, addPayload, params);

  if (isMainStage(currentTime)) {
    postLinksRequests.add(1);
    postLinksDuration.add(addResponse.timings.duration);

    if (addResponse.status === 200) {
      postLinks200.add(1);
    } else if (addResponse.status === 500) {
      postLinks500.add(1);
      return;
    } else if (addResponse.status === 502 || addResponse.status === 504) {
      postLinks502Or504.add(1);
      return;
    } else {
      postLinksOtherErrors.add(1);
      return;
    }
  }

  const deletePayload = JSON.stringify({
    link: link,
  });

  http.del(`${BASE_URL}/links`, deletePayload, params);
}

export default function () {
  const chatId = randomChatId();

  const shouldWrite = Math.random() < 0.01;

  if (shouldWrite) {
    addAndDeleteLink(chatId);
  } else {
    getLinks(chatId);
  }
}

/**
 * @param {any} data
 * @returns {Record<string, string>}
 */
export function handleSummary(data) {
  const getRequests = data.metrics.get_links_requests?.values.count || 0;
  const postRequests = data.metrics.post_links_requests?.values.count || 0;

  const report = {
    test_config: {
      vus: VUS,
      chats_count: CHATS_COUNT,
      stage_duration_seconds: STAGE_S,
    },
    get_links: {
      request: "GET /links",
      rps: getRequests / STAGE_S,
      avg_ms: data.metrics.get_links_duration?.values.avg || 0,
      p50_ms: data.metrics.get_links_duration?.values.med || 0,
      p99_ms: data.metrics.get_links_duration?.values["p(99)"] || 0,
      status_200: data.metrics.get_links_200?.values.count || 0,
      status_500: data.metrics.get_links_500?.values.count || 0,
      status_502_504: data.metrics.get_links_502_or_504?.values.count || 0,
      other_errors: data.metrics.get_links_other_errors?.values.count || 0,
    },
    post_links: {
      request: "POST /links",
      rps: postRequests / STAGE_S,
      avg_ms: data.metrics.post_links_duration?.values.avg || 0,
      p50_ms:
        data.metrics.post_links_duration?.values["p(50)"] ||
        data.metrics.post_links_duration?.values.med ||
        0,
      p99_ms: data.metrics.post_links_duration?.values["p(99)"] || 0,
      status_200: data.metrics.post_links_200?.values.count || 0,
      status_500: data.metrics.post_links_500?.values.count || 0,
      status_502_504: data.metrics.post_links_502_or_504?.values.count || 0,
      other_errors: data.metrics.post_links_other_errors?.values.count || 0,
    },
  };

  return {
    [RESULT_FILE]: JSON.stringify(report, null, 2),
  };
}
