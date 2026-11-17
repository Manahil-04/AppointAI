const Joi = require('joi');
const { objectId } = require('./custom.validation'); // if needed for agent ids etc

// Create Call validation
const createCall = {
  body: Joi.object().keys({
    type: Joi.string().valid('Inbound', 'Outbound').required(),
    patient: Joi.object({
      name: Joi.string().required(),
      phone: Joi.string().required(),
    }).required(),
    agent: Joi.string().required(),
    purpose: Joi.string().allow("", null).optional(),
    success: Joi.string().allow("", null).optional(),
    summary: Joi.string().required(),
    duration: Joi.number().positive().required(),
  }),
};

const latencyStat = Joi.object({
  avg: Joi.number(), p50: Joi.number(), p95: Joi.number(), max: Joi.number(), n: Joi.number().integer(),
});

// Call reported by the voice runtime. Re-sending the same externalId updates the call.
const ingestCall = {
  body: createCall.body.keys({
    duration: Joi.number().min(0).required(),
    externalId: Joi.string().max(200).required(),
    startedAt: Joi.date().iso().optional(),
    endedAt: Joi.date().iso().optional(),
    transcript: Joi.array().max(500).items(Joi.object({
      role: Joi.string().valid('agent', 'contact').required(),
      text: Joi.string().allow('').max(5000).required(),
      at: Joi.date().iso().optional(),
      interrupted: Joi.boolean().optional(),
      latency: Joi.object().pattern(Joi.string(), Joi.number()).optional(),
    })).optional(),
    latency: Joi.object().pattern(Joi.string(), latencyStat).optional(),
  }),
};

// No body validations needed for GET routes, but for params-based routes:
const getCallsByAgent = {
  params: Joi.object().keys({
    agent: Joi.string().required(),
  }),
};

const getAverageDurationByAgent = {
  params: Joi.object().keys({
    agent: Joi.string().required(),
  }),
};

module.exports = {
  createCall,
  ingestCall,
  getCallsByAgent,
  getAverageDurationByAgent,
};
