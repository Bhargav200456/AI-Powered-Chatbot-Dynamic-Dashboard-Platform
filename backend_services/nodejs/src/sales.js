const pool = require("./db");

const PRODUCTS = [
    ["Laptop", "Computers", 900],
    ["Monitor", "Computers", 240],
    ["Phone", "Mobile", 600],
    ["Tablet", "Mobile", 380],
    ["Headphones", "Audio", 120],
    ["Speaker", "Audio", 90],
    ["Keyboard", "Accessories", 55],
    ["Mouse", "Accessories", 30]
];
const REGIONS = ["North", "South", "East", "West"];

const METRICS = {
    revenue: "COALESCE(SUM(quantity * unit_price), 0)",
    orders: "COUNT(*)",
    units: "COALESCE(SUM(quantity), 0)",
    avg_order_value: "COALESCE(AVG(quantity * unit_price), 0)"
};

const GROUPS = {
    month: "to_char(order_date, 'YYYY-MM')",
    region: "region",
    category: "category",
    product: "product"
};

// Fixed seed, so every machine gets the same sample figures.
function seededRandom(seed) {
    return () => {
        seed = (seed * 48271) % 2147483647;
        return seed / 2147483647;
    };
}

async function initSales() {
    await pool.query(`
        CREATE TABLE IF NOT EXISTS sales (
            id SERIAL PRIMARY KEY,
            order_date DATE NOT NULL,
            product TEXT NOT NULL,
            category TEXT NOT NULL,
            region TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price NUMERIC(10, 2) NOT NULL
        )
    `);

    const { rows } = await pool.query("SELECT COUNT(*)::int AS count FROM sales");
    if (rows[0].count > 0) return;

    const random = seededRandom(42);
    const values = [];
    const placeholders = [];

    // 1500 sample orders spread over the last 18 months.
    for (let i = 0; i < 1500; i++) {
        const [product, category, price] = PRODUCTS[Math.floor(random() * PRODUCTS.length)];
        const date = new Date(Date.now() - Math.floor(random() * 548) * 86400000);
        const n = values.length;
        placeholders.push(`($${n + 1}, $${n + 2}, $${n + 3}, $${n + 4}, $${n + 5}, $${n + 6})`);
        values.push(
            date.toISOString().slice(0, 10),
            product,
            category,
            REGIONS[Math.floor(random() * REGIONS.length)],
            1 + Math.floor(random() * 5),
            price
        );
    }

    await pool.query(
        `INSERT INTO sales (order_date, product, category, region, quantity, unit_price)
         VALUES ${placeholders.join(", ")}`,
        values
    );
    console.log("Added sample sales data to the empty sales table.");
}

async function getSchema() {
    const { rows } = await pool.query(`
        SELECT to_char(MIN(order_date), 'YYYY-MM-DD') AS first_date,
               to_char(MAX(order_date), 'YYYY-MM-DD') AS last_date,
               ARRAY_AGG(DISTINCT region) AS regions,
               ARRAY_AGG(DISTINCT category) AS categories,
               ARRAY_AGG(DISTINCT product) AS products
        FROM sales
    `);

    return {
        metrics: Object.keys(METRICS),
        group_by: Object.keys(GROUPS),
        ...rows[0]
    };
}

// Only whitelisted SQL fragments are interpolated; user values are parameters.
async function querySales(body) {
    const { metric = "revenue", group_by, limit } = body;

    if (!Object.hasOwn(METRICS, metric)) {
        return { error: `Unknown metric. Use one of: ${Object.keys(METRICS).join(", ")}` };
    }
    if (group_by && !Object.hasOwn(GROUPS, group_by)) {
        return { error: `Unknown group_by. Use one of: ${Object.keys(GROUPS).join(", ")}` };
    }

    const where = [];
    const values = [];
    const filters = [
        ["start_date", "order_date >="],
        ["end_date", "order_date <="],
        ["region", "region ILIKE"],
        ["category", "category ILIKE"]
    ];

    for (const [key, condition] of filters) {
        if (body[key]) {
            values.push(body[key]);
            where.push(`${condition} $${values.length}`);
        }
    }

    const whereSql = where.length ? `WHERE ${where.join(" AND ")}` : "";
    const value = `ROUND((${METRICS[metric]})::numeric, 2)::float AS value`;

    let sql = `SELECT ${value} FROM sales ${whereSql}`;

    if (group_by) {
        const order = group_by === "month" ? "label ASC" : "value DESC";
        sql = `SELECT ${GROUPS[group_by]} AS label, ${value}
               FROM sales ${whereSql} GROUP BY label ORDER BY ${order}`;

        const max = Number.parseInt(limit, 10);
        if (max > 0) {
            values.push(max);
            sql += ` LIMIT $${values.length}`;
        }
    }

    const { rows } = await pool.query(sql, values);

    return group_by
        ? { metric, group_by, rows }
        : { metric, value: rows[0].value };
}

module.exports = { initSales, getSchema, querySales };
