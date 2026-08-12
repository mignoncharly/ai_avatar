type ClientErrorPayload = {
  message: string;
  stack?: string;
  digest?: string;
};

export function reportClientError(error: Error & { digest?: string }) {
  const endpoint = process.env.NEXT_PUBLIC_ERROR_TRACKING_ENDPOINT;
  const payload: ClientErrorPayload = {
    message: error.message,
    stack: error.stack,
    digest: error.digest,
  };

  if (!endpoint) {
    console.error("client error", payload);
    return;
  }

  const body = JSON.stringify(payload);
  if (navigator.sendBeacon) {
    navigator.sendBeacon(endpoint, new Blob([body], { type: "application/json" }));
    return;
  }

  void fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body,
    keepalive: true,
  });
}
