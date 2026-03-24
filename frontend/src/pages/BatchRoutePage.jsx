import React, { useState } from "react";
import {
  Box, TextField, Button, CircularProgress, Alert, Typography,
  Paper, Chip, Table, TableHead, TableRow, TableCell,
  TableBody, TableContainer,
} from "@mui/material";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell,
} from "recharts";
import { routeBatch } from "../services/ticketApi";

const CATEGORY_COLORS = {
  billing: "#ff9800", technical: "#f44336", account: "#2196f3",
  shipping: "#9c27b0", returns: "#4caf50",
};

const PLACEHOLDER = `I was charged twice for my subscription this month
The app keeps crashing every time I open it
I need to change my email address on the account
My order has not arrived yet and it has been two weeks
I want to return the product I bought last week`;

export default function BatchRoutePage() {
  const [input, setInput] = useState("");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleBatch = async () => {
    const tickets = input.split("\n").map((t) => t.trim()).filter(Boolean);
    if (!tickets.length) return;
    setLoading(true);
    setError("");
    try {
      const res = await routeBatch(tickets);
      setResults(res.data.map((r, i) => ({ ...r, text: tickets[i] })));
    } catch (e) {
      setError(e.response?.data?.detail || "Batch routing failed.");
    } finally {
      setLoading(false);
    }
  };

  // Build chart data: count per category
  const categoryCounts = results.reduce((acc, r) => {
    acc[r.category] = (acc[r.category] || 0) + 1;
    return acc;
  }, {});
  const chartData = Object.entries(categoryCounts).map(([name, count]) => ({
    name, count, fill: CATEGORY_COLORS[name] || "#607d8b",
  }));

  return (
    <Box>
      <Typography variant="h6" gutterBottom>Batch Route (one ticket per line)</Typography>

      <TextField
        fullWidth multiline rows={6}
        label="Enter tickets (one per line)"
        placeholder={PLACEHOLDER}
        value={input}
        onChange={(e) => setInput(e.target.value)}
        sx={{ mb: 2 }}
      />

      <Button variant="contained" fullWidth size="large"
        disabled={!input.trim() || loading} onClick={handleBatch}
        startIcon={loading ? <CircularProgress size={18} color="inherit" /> : null}
      >
        {loading ? "Routing..." : "Route All Tickets"}
      </Button>

      {error && <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert>}

      {results.length > 0 && (
        <Box sx={{ mt: 3 }}>
          <Typography variant="subtitle1" fontWeight="bold" gutterBottom>
            Routing Summary — {results.length} tickets
          </Typography>

          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={chartData}>
              <XAxis dataKey="name" />
              <YAxis allowDecimals={false} />
              <Tooltip />
              <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                {chartData.map((entry, i) => (
                  <Cell key={i} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>

          <TableContainer component={Paper} sx={{ mt: 2 }}>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>#</TableCell>
                  <TableCell>Ticket</TableCell>
                  <TableCell>Category</TableCell>
                  <TableCell>Department</TableCell>
                  <TableCell>Priority</TableCell>
                  <TableCell>Confidence</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {results.map((r, i) => (
                  <TableRow key={i}>
                    <TableCell>{i + 1}</TableCell>
                    <TableCell sx={{ maxWidth: 220, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {r.text}
                    </TableCell>
                    <TableCell>
                      <Chip label={r.category} size="small"
                        sx={{ bgcolor: CATEGORY_COLORS[r.category], color: "#fff" }} />
                    </TableCell>
                    <TableCell>{r.routing.department}</TableCell>
                    <TableCell>
                      <Chip label={r.routing.priority} size="small"
                        color={r.routing.priority === "high" ? "error" : r.routing.priority === "medium" ? "warning" : "success"} />
                    </TableCell>
                    <TableCell>{(r.confidence * 100).toFixed(1)}%</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Box>
      )}
    </Box>
  );
}
