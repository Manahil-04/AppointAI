const mongoose = require('mongoose');

const assistanceRequestSchema = new mongoose.Schema(
  {
    owner: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true, index: true },
    kind: { type: String, enum: ['setup', 'integration', 'other'], default: 'setup' },
    company: { type: String, required: true, maxlength: 200 },
    contactName: { type: String, default: '', maxlength: 200 },
    contactEmail: { type: String, required: true, maxlength: 200 },
    contactPhone: { type: String, default: '', maxlength: 50 },
    useCase: { type: String, default: '', maxlength: 200 },
    monthlyVolume: { type: String, default: '', maxlength: 50 },
    systems: { type: String, default: '', maxlength: 1000 },
    details: { type: String, default: '', maxlength: 5000 },
    status: { type: String, enum: ['received', 'in_review', 'scheduled', 'closed'], default: 'received' },
  },
  { timestamps: true }
);

module.exports = mongoose.model('AssistanceRequest', assistanceRequestSchema);
