const agentService = require('../services/agentService');

const fail = (res, err, message) => res.sendResponse(500, false, message, { error: err.message });

const listAgents = async (req, res) => {
  try {
    const agents = await agentService.listAgents(req.user.id);
    res.sendResponse(200, true, 'Agents fetched successfully', agents);
  } catch (err) {
    fail(res, err, 'Failed to fetch agents');
  }
};

const getAgent = async (req, res) => {
  try {
    const agent = await agentService.getAgent(req.user.id, req.params.id);
    if (!agent) return res.sendResponse(404, false, 'Agent not found');
    res.sendResponse(200, true, 'Agent fetched successfully', agent);
  } catch (err) {
    fail(res, err, 'Failed to fetch agent');
  }
};

const createAgent = async (req, res) => {
  try {
    const agent = await agentService.createAgent(req.user.id, req.body);
    res.sendResponse(201, true, 'Agent created successfully', agent);
  } catch (err) {
    fail(res, err, 'Failed to create agent');
  }
};

const updateAgent = async (req, res) => {
  try {
    const agent = await agentService.updateAgent(req.user.id, req.params.id, req.body);
    if (!agent) return res.sendResponse(404, false, 'Agent not found');
    res.sendResponse(200, true, 'Agent updated successfully', agent);
  } catch (err) {
    fail(res, err, 'Failed to update agent');
  }
};

const deleteAgent = async (req, res) => {
  try {
    const agent = await agentService.deleteAgent(req.user.id, req.params.id);
    if (!agent) return res.sendResponse(404, false, 'Agent not found');
    res.sendResponse(200, true, 'Agent deleted successfully', { _id: agent._id });
  } catch (err) {
    fail(res, err, 'Failed to delete agent');
  }
};

const duplicateAgent = async (req, res) => {
  try {
    const agent = await agentService.duplicateAgent(req.user.id, req.params.id);
    if (!agent) return res.sendResponse(404, false, 'Agent not found');
    res.sendResponse(201, true, 'Agent duplicated successfully', agent);
  } catch (err) {
    fail(res, err, 'Failed to duplicate agent');
  }
};

module.exports = { listAgents, getAgent, createAgent, updateAgent, deleteAgent, duplicateAgent };
