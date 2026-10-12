const Joi = require('joi');

const signUp = {
  body: Joi.object().keys({
    email: Joi.string().email().required(),
    password: Joi.string().min(8).required(),
    name: Joi.string().allow('', null).optional(),
    gender: Joi.string().valid('Male', 'Female', 'Other').optional(),
    phone: Joi.string().allow('', null).optional(),
  }),
};

const login = {
  body: Joi.object().keys({
    email: Joi.string().email().required(),
    password: Joi.string().required(),
  }),
};

module.exports = {
  signUp,
  login,
};
