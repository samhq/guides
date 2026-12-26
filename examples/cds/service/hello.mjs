// The smallest CDS service: one patient-view service that always answers with one card.
// It checks nothing and fetches nothing, so it is for Part 3 only.
//
//   node hello.mjs        then: curl http://localhost:3300/cds-services
import { createServer } from "node:http";

const PORT = Number(process.env.PORT ?? 3300);  // safety-ok: a setting, not a value from health data

const discovery = {
  services: [{
    hook: "patient-view",
    id: "hello",
    title: "Hello",
    description: "Says hello to whoever opens a chart.",
  }],
};

createServer(async (req, res) => {
  const reply = (status, body) => {
    res.writeHead(status, { "Content-Type": "application/json", "Access-Control-Allow-Origin": "*" });
    res.end(JSON.stringify(body));
  };
  if (req.method === "GET" && req.url === "/cds-services") return reply(200, discovery);
  if (req.method === "POST" && req.url === "/cds-services/hello") {
    let raw = "";
    for await (const chunk of req) raw += chunk;
    const request = JSON.parse(raw);
    return reply(200, {
      cards: [{
        summary: `Hello! You opened the chart of patient ${request.context.patientId}.`,
        indicator: "info",
        source: { label: "Hello service" },
      }],
    });
  }
  reply(404, { error: "not found" });
}).listen(PORT, () => console.log(`http://localhost:${PORT}/cds-services`));
