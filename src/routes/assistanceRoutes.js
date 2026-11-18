const express = require('express');
const router = express.Router();
const validate = require('../middlewares/validate');
const assistanceValidation = require('../validations/assistanceValidation');
const AssistanceRequest = require('../models/assistanceRequestModel');

// Managed setup / custom integration requests, scoped to the requesting user.
router.get('/', async (req, res) => {
  try {
    const requests = await AssistanceRequest.find({ owner: req.user.id }).sort({ createdAt: -1 });
    res.sendResponse(200, true, 'Requests fetched successfully', requests);
  } catch (err) {
    res.sendResponse(500, false, 'Failed to fetch requests', { error: err.message });
  }
});

router.post('/', validate(assistanceValidation.createRequest), async (req, res) => {
  try {
    const request = await AssistanceRequest.create({ ...req.body, owner: req.user.id });
    res.sendResponse(201, true, 'Request submitted successfully', request);
  } catch (err) {
    res.sendResponse(500, false, 'Failed to submit request', { error: err.message });
  }
});

module.exports = router;
