const { DaprClient } = require("@dapr/dapr");

const daprClient = new DaprClient();

async function validateReadingActivity(_ctx, reading) {
  return typeof reading.kwh === "number" && reading.kwh >= 0;
}

async function storeReadingActivity(_ctx, reading) {
  await daprClient.state.save("statestore", [{ key: `reading-${reading.meterId}`, value: reading }]);
}

module.exports = { validateReadingActivity, storeReadingActivity };
