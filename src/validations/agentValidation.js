const Joi = require('joi');
const { objectId } = require('./custom.validation');

const DAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'];
const time = Joi.string().pattern(/^([01]\d|2[0-3]):[0-5]\d$/);

// Editable agent fields. Unknown keys (_id, owner, timestamps…) are stripped,
// so clients can send back what they received without tripping validation.
const agentFields = {
  name: Joi.string().trim().min(1).max(120),
  description: Joi.string().allow('').max(1000),
  useCase: Joi.string().max(60),
  templateKey: Joi.string().allow('').max(60),
  status: Joi.string().valid('draft', 'live', 'paused'),
  direction: Joi.string().valid('inbound', 'outbound'),
  runtimeName: Joi.string().allow('').trim().max(120),
  language: Joi.string().max(20),
  timezone: Joi.string().max(60),
  greeting: Joi.string().allow('').max(2000),
  instructions: Joi.string().allow('').max(20000),
  goals: Joi.array().items(Joi.string().trim().max(200)).max(20),
  guardrails: Joi.string().allow('').max(5000),
  voice: Joi.object({
    provider: Joi.string().max(40),
    voiceId: Joi.string().allow('').max(120),
    rate: Joi.number().min(0.5).max(2),
  }),
  tools: Joi.array().items(Joi.string().max(60)).max(40),
  transfer: Joi.object({
    enabled: Joi.boolean(),
    number: Joi.string().allow('').pattern(/^\+?[0-9\s\-().]{0,20}$/),
  }),
  schedule: Joi.object({
    days: Joi.array()
      .items(
        Joi.object({
          day: Joi.string().valid(...DAYS).required(),
          enabled: Joi.boolean(),
          start: time,
          end: time,
        }).options({ stripUnknown: true })
      )
      .max(7),
  }),
  limits: Joi.object({
    maxDurationSec: Joi.number().integer().min(30).max(3600),
    retries: Joi.number().integer().min(0).max(5),
  }),
};

const idParam = { params: Joi.object().keys({ id: Joi.string().custom(objectId).required() }) };

const createAgent = {
  body: Joi.object()
    .keys({ ...agentFields, name: agentFields.name.required() })
    .options({ stripUnknown: true }),
};

const updateAgent = {
  ...idParam,
  body: Joi.object().keys(agentFields).min(1).options({ stripUnknown: true }),
};

module.exports = {
  createAgent,
  updateAgent,
  getAgent: idParam,
  deleteAgent: idParam,
  duplicateAgent: idParam,
};
