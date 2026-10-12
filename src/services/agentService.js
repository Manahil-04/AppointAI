const Agent = require('../models/agentModel');
const User = require('../models/userModel');

const weekdays = () =>
  ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'].map((day) => ({
    day,
    enabled: !['sat', 'sun'].includes(day),
    start: '09:00',
    end: '17:00',
  }));

// The three agents already implemented by the voice runtime (backend/outbound).
// Seeded once per account so existing call records line up with an agent.
const BUILT_IN_AGENTS = [
  {
    seedKey: 'confirm-agent',
    name: 'Confirm Agent',
    description: 'Calls ahead of appointments to confirm, reschedule or cancel, and transfers to staff on request.',
    useCase: 'confirmation',
    templateKey: 'confirmation',
    status: 'live',
    direction: 'outbound',
    runtimeName: 'confirm-agent',
    greeting: 'Hello, this is your scheduling assistant calling about your upcoming appointment.',
    instructions:
      'You are calling to confirm an upcoming appointment. Greet the customer, confirm their identity, remind them of the appointment details and ask whether they can confirm or need to reschedule. Offer available slots based on their preferences. If they cancel, offer to rebook. If they ask for a person, transfer the call. Always confirm final details before ending the call.',
    goals: ['Confirm attendance', 'Reschedule when needed'],
    tools: ['transfer_call', 'end_call', 'check_available_slots', 'confirm_appointment', 'reschedule_appointment', 'cancel_appointment', 'get_contact_preferences'],
    transfer: { enabled: true, number: '' },
  },
  {
    seedKey: 'rebook-agent',
    name: 'Rebooking Agent',
    description: 'Follows up on no-shows and cancellations, rebooks on the spot and records the reason for the miss.',
    useCase: 'rebooking',
    templateKey: 'rebooking',
    status: 'live',
    direction: 'outbound',
    runtimeName: 'rebook-agent',
    greeting: "Hi, we noticed you missed your recent appointment and wanted to help you rebook.",
    instructions:
      'You are following up with someone who missed or cancelled an appointment. Be understanding. Ask what got in the way and record the reason, then offer to rebook using their preferences. Confirm the new time clearly before ending the call.',
    goals: ['Rebook missed appointments', 'Capture reasons for no-shows'],
    tools: ['end_call', 'check_available_slots', 'reschedule_appointment', 'record_miss_reason', 'get_contact_preferences'],
  },
  {
    seedKey: 'intake-agent',
    name: 'Intake Agent',
    description: 'Helps new customers complete onboarding forms — resends links, explains sections or collects details by voice.',
    useCase: 'intake',
    templateKey: 'intake',
    status: 'live',
    direction: 'outbound',
    runtimeName: 'intake-agent',
    greeting: "Welcome! I'm calling to help you complete your onboarding forms.",
    instructions:
      'You help new customers complete their intake forms. Check which forms are incomplete, offer to resend the secure link or walk them through it live, collect details verbally if they prefer, and schedule a follow-up if now is not a good time. Update their status before ending the call.',
    goals: ['Complete onboarding before the first visit'],
    tools: ['end_call', 'check_form_status', 'provide_portal_link', 'explain_form_sections', 'collect_information_verbally', 'schedule_follow_up', 'update_contact_status'],
  },
];

const seedBuiltIns = async (owner) => {
  const docs = BUILT_IN_AGENTS.map((a) => ({ ...a, owner, schedule: { days: weekdays() } }));
  try {
    await Agent.insertMany(docs, { ordered: false });
  } catch (err) {
    // Duplicate seedKey from a concurrent first load is expected — anything else isn't.
    if (err.code !== 11000 && !(err.writeErrors || []).every((e) => e.code === 11000)) throw err;
  }
};

const listAgents = async (owner) => {
  // Atomically claim the one-time seed so concurrent first loads don't double up,
  // and so an account that deletes every agent isn't re-seeded.
  const claimed = await User.findOneAndUpdate(
    { _id: owner, agentsSeededAt: null },
    { $set: { agentsSeededAt: new Date() } }
  );
  if (claimed) await seedBuiltIns(owner);
  return Agent.find({ owner }).sort({ updatedAt: -1 });
};

const getAgent = (owner, id) => Agent.findOne({ _id: id, owner });

const createAgent = (owner, data) => Agent.create({ ...data, owner });

const updateAgent = (owner, id, data) =>
  Agent.findOneAndUpdate({ _id: id, owner }, { $set: data }, { new: true, runValidators: true });

const deleteAgent = (owner, id) => Agent.findOneAndDelete({ _id: id, owner });

const duplicateAgent = async (owner, id) => {
  const src = await Agent.findOne({ _id: id, owner }).lean();
  if (!src) return null;
  // eslint-disable-next-line no-unused-vars
  const { _id, createdAt, updatedAt, seedKey, __v, ...rest } = src;
  return Agent.create({ ...rest, owner, name: `${src.name} (copy)`, status: 'draft', runtimeName: '' });
};

module.exports = { listAgents, getAgent, createAgent, updateAgent, deleteAgent, duplicateAgent };
