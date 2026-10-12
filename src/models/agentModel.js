const mongoose = require('mongoose');

const scheduleDaySchema = new mongoose.Schema(
  {
    day: { type: String, enum: ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'], required: true },
    enabled: { type: Boolean, default: true },
    start: { type: String, default: '09:00' },
    end: { type: String, default: '17:00' },
  },
  { _id: false }
);

const agentSchema = new mongoose.Schema(
  {
    owner: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true, index: true },
    name: { type: String, required: true, trim: true, maxlength: 120 },
    description: { type: String, default: '', maxlength: 1000 },
    useCase: { type: String, default: 'custom' },
    templateKey: { type: String, default: '' },
    // Set only for agents seeded from the built-in voice runtime, so seeding is idempotent.
    seedKey: { type: String },
    status: { type: String, enum: ['draft', 'live', 'paused'], default: 'draft' },
    direction: { type: String, enum: ['inbound', 'outbound'], default: 'outbound' },
    // Worker name registered with the voice runtime (e.g. "confirm-agent"). Calls are matched on this.
    runtimeName: { type: String, default: '', trim: true, maxlength: 120 },
    language: { type: String, default: 'en-US' },
    timezone: { type: String, default: 'America/New_York' },
    greeting: { type: String, default: '', maxlength: 2000 },
    instructions: { type: String, default: '', maxlength: 20000 },
    goals: { type: [String], default: [] },
    guardrails: { type: String, default: '', maxlength: 5000 },
    voice: {
      provider: { type: String, default: 'elevenlabs' },
      voiceId: { type: String, default: '' },
      rate: { type: Number, default: 1 },
    },
    tools: { type: [String], default: [] },
    transfer: {
      enabled: { type: Boolean, default: false },
      number: { type: String, default: '' },
    },
    schedule: {
      days: { type: [scheduleDaySchema], default: [] },
    },
    limits: {
      maxDurationSec: { type: Number, default: 300 },
      retries: { type: Number, default: 1 },
    },
  },
  { timestamps: true }
);

agentSchema.index(
  { owner: 1, seedKey: 1 },
  { unique: true, partialFilterExpression: { seedKey: { $type: 'string' } } }
);

module.exports = mongoose.model('Agent', agentSchema);
