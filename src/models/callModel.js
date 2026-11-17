const mongoose = require('mongoose');

const callSchema = new mongoose.Schema({
  type: {
    type: String,
    enum: ['Inbound', 'Outbound'],
    required: true,
  },
  patient: {
    name: { type: String, required: true },
    phone: { type: String, required: true },
  },
  agent: {
    type: String,
    required: true,
  },
  purpose: {
    type: String, // optional for inbound calls
  },
  success: {
    type: String,
    // enum: ['true', 'false'],
  },
  summary: {
    type: String,
    required: true,
  },
  duration: {
    type: Number, // in seconds (recommended for easier KPI calculation)
    required: true,
  },
  // Fields below are reported by the voice runtime (POST /ingest/calls).
  externalId: {
    type: String, // LiveKit room name; makes re-reporting a call idempotent
  },
  startedAt: Date,
  endedAt: Date,
  transcript: [{
    _id: false,
    role: { type: String, enum: ['agent', 'contact'] },
    text: String,
    at: Date,
    interrupted: Boolean,
    // Per-turn latency in seconds, as reported by LiveKit Agents.
    latency: { type: mongoose.Schema.Types.Mixed },
  }],
  // Call-level latency stats: { e2e: { avg, p50, p95, max, n }, llmTtft: {...}, ... }
  latency: { type: mongoose.Schema.Types.Mixed },
}, { timestamps: true });

callSchema.index({ externalId: 1 }, { unique: true, partialFilterExpression: { externalId: { $type: 'string' } } });

module.exports = mongoose.model('Call', callSchema);
