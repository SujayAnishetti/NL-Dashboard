// -------------------------------------------------------------------
// Commands to create and populate a mock database for the Flask App
// -------------------------------------------------------------------
// To run this file, open your terminal and use the MongoDB Shell:
// mongosh < mongo_setup.js
// -------------------------------------------------------------------

// 1. Switch to a new database named 'powerbi_data'
// If it doesn't exist, MongoDB will create it upon first insertion.
use('powerbi_data');

console.log("Switched to 'powerbi_data' database.");

// 2. Drop existing collections to ensure a fresh start
db.sales_transactions.drop();
db.revenue_by_month.drop();
db.user_signups.drop();

console.log("Cleared existing collections.");

// 3. Create and populate the 'sales_transactions' collection
// We're inserting individual "sales events" rather than pre-aggregated data.
db.sales_transactions.insertMany([
{ region: 'North', amount: 80000 },
{ region: 'East', amount: 150000 },
{ region: 'South', amount: 60000 },
{ region: 'West', amount: 120000 },
{ region: 'North', amount: 100000 },
{ region: 'East', amount: 200000 },
{ region: 'South', amount: 130000 },
{ region: 'West', amount: 90000 },
{ region: 'North', amount: 100000 },
{ region: 'East', amount: 100000 },
{ region: 'West', amount: 110000 },
]);
console.log("Populated 'sales_transactions' collection.");

// 4. Create and populate the 'revenue_by_month' collection
db.revenue_by_month.insertMany([
{ month: 'January', revenue: 12000 },
{ month: 'February', revenue: 15000 },
{ month: 'March', revenue: 18000 },
{ month: 'April', revenue: 13000 },
{ month: 'May', revenue: 21000 },
{ month: 'June', revenue: 25000 }
]);
console.log("Populated 'revenue_by_month' collection.");

// 5. Create and populate the 'user_signups' collection
db.user_signups.insertMany([
{ quarter: 'Q1', signups: 1100 },
{ quarter: 'Q2', signups: 1450 },
{ quarter: 'Q3', signups: 2300 },
{ quarter: 'Q4', signups: 1800 }
]);
console.log("Populated 'user_signups' collection.");

console.log("\nDatabase setup complete!");