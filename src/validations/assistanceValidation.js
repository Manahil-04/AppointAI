const Joi = require('joi');

const createRequest = {
  body: Joi.object()
    .keys({
      kind: Joi.string().valid('setup', 'integration', 'other').default('setup'),
      company: Joi.string().trim().min(1).max(200).required(),
      contactName: Joi.string().allow('').max(200),
      contactEmail: Joi.string().email().required(),
      contactPhone: Joi.string().allow('').max(50),
      useCase: Joi.string().allow('').max(200),
      monthlyVolume: Joi.string().allow('').max(50),
      systems: Joi.string().allow('').max(1000),
      details: Joi.string().allow('').max(5000),
    })
    .options({ stripUnknown: true }),
};

module.exports = { createRequest };
