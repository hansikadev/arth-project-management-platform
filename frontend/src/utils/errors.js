export function getErrorMessage(error, fallback = 'Something went wrong. Please try again.') {
  if (!error) return fallback;
  if (error.code === 'ECONNABORTED') return 'The server took too long to respond. Please try again.';
  if (!error.response) return "Can't reach the server. Check your connection and try again.";
  const { status, data } = error.response;
  if (status >= 500) return 'The server ran into a problem. Please try again in a moment.';
  return data?.message || fallback;
}

export function getErrorCode(error) {
  return error?.response?.data?.error?.code;
}

export function getStatus(error) {
  return error?.response?.status;
}

/** Map backend validation details ({field, message}[]) to an object keyed by field. */
export function getFieldErrors(error) {
  const details = error?.response?.data?.error?.details;
  if (!Array.isArray(details)) return {};
  return details.reduce((acc, d) => (d.field && !acc[d.field] ? { ...acc, [d.field]: d.message } : acc), {});
}
