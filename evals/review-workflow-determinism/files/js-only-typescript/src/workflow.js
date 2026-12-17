const { randomUUID } = require("crypto");
const { validateReadingActivity, storeReadingActivity } = require("./activities");

const meterReadingWorkflow = async function* (ctx, reading) {
  const receivedAt = Date.now();
  const batchId = randomUUID();
  console.log(`Reading ${reading.meterId} received in batch ${batchId}`);

  const valid = yield ctx.callActivity(validateReadingActivity, reading);
  if (!valid) {
    return { meterId: reading.meterId, stored: false, receivedAt };
  }
  yield ctx.callActivity(storeReadingActivity, reading);
  return { meterId: reading.meterId, stored: true, receivedAt };
};

module.exports = { meterReadingWorkflow };
