const express = require('express');
const router = express.Router();
const callController = require('../controllers/callContoller');
const validate = require('../middlewares/validate');
const requireAgentKey = require('../middlewares/agentKey');
const callValidation = require('../validations/callValidation');

// Voice runtime reports a finished call (transcript + latency)
router.post('/calls', requireAgentKey, validate(callValidation.ingestCall), callController.ingestCall);

module.exports = router;
