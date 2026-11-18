const express = require('express');
const router = express.Router();
const agentController = require('../controllers/agentController');
const validate = require('../middlewares/validate');
const agentValidation = require('../validations/agentValidation');

// All routes are scoped to the authenticated user (req.user.id).
router.get('/', agentController.listAgents);
router.post('/', validate(agentValidation.createAgent), agentController.createAgent);
router.get('/:id', validate(agentValidation.getAgent), agentController.getAgent);
router.put('/:id', validate(agentValidation.updateAgent), agentController.updateAgent);
router.delete('/:id', validate(agentValidation.deleteAgent), agentController.deleteAgent);
router.post('/:id/duplicate', validate(agentValidation.duplicateAgent), agentController.duplicateAgent);

module.exports = router;
