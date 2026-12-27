const express = require("express");
const cors = require("cors");
require("./db"); // loads the root .env
const { initSales, getSchema, querySales } = require("./sales");

const app = express();

app.use(cors());
app.use(express.json());

app.get("/", (req, res) => {
    res.json({ message: "Node.js Backend is running successfully!" });
});

app.get("/health", (req, res) => {
    res.json({ status: "healthy", backend: "Node.js" });
});

app.get("/sales/schema", async (req, res) => {
    res.json(await getSchema());
});

app.post("/sales/query", async (req, res) => {
    const result = await querySales(req.body || {});
    res.status(result.error ? 400 : 200).json(result);
});

app.use((error, req, res, next) => {
    console.error(error.message);
    res.status(500).json({ error: "Database request failed" });
});

const PORT = process.env.NODE_PORT || 5000;

initSales()
    .catch((error) => console.error("Database setup failed:", error.message))
    .finally(() => {
        app.listen(PORT, () => {
            console.log(`Node.js server running on http://localhost:${PORT}`);
        });
    });
