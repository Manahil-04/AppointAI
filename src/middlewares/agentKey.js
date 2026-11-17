const crypto = require('crypto');

// Authenticates the voice runtime by a shared secret in the `x-agent-key` header.
// Ingest is disabled entirely when AGENT_INGEST_KEY isn't configured.
const requireAgentKey = (req, res, next) => {
  const expected = process.env.AGENT_INGEST_KEY;
  if (!expected) {
    return res.sendResponse(503, false, "Call ingest is not configured");
  }

  const given = req.headers['x-agent-key'];
  const a = Buffer.from(String(given || ''));
  const b = Buffer.from(expected);
  if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) {
    return res.sendResponse(401, false, "Invalid agent key");
  }

  return next();
};

module.exports = requireAgentKey;
