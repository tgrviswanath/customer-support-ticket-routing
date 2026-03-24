import React, { useState } from "react";
import {
  Box, TextField, Button, CircularProgress, Alert,
  Paper, Typography, Chip, LinearProgress, Divider, Grid,
} from "@mui/material";
import BusinessIcon from "@mui/icons-material/Business";
import AccessTimeIcon from "@mui/icons-material/AccessTime";
import PriorityHighIcon from "@mui/icons-material/PriorityHigh";
import { routeTicket } from "../services/ticketApi";

const CATEGORY_COLORS = {
  billing: "warning", technical: "error", account: "info",
  shipping: "secondary", returns: "success",
};

const PRIORITY_COLORS = { high: "error", medium: "warning", low: "success" };

const EXAMPLES = [
  "I was charged twice for my subscription this month",
  "The app keeps crashing every time I open it",
  "I need to change my email address on the account",
  "My order has not arrived yet and it has been two weeks",
  "I want to return the product I bought last week",
];

export default function SingleRoutePage() {
  const [text, setText] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleRoute = async () => {
    if (!text.trim()) return;
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const res = await routeTicket(text);
      setResult(res.data);
    } catch (e) {
      setError(e.response?.data?.detail || "Routing failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box>
      <Typography variant="h6" gutterBottom>Route a Support Ticket</Typography>

      <Box sx={{ display: "flex", flexWrap: "wrap", gap: 1, mb: 2 }}>
        {EXAMPLES.map((ex, i) => (
          <Chip key={i} label={`Example ${i + 1}`} size="small" variant="outlined"
            onClick={() => setText(ex)} clickable />
        ))}
      </Box>

      <TextField
        fullWidth multiline rows={4}
        label="Describe your support issue"
        value={text}
        onChange={(e) => setText(e.target.value)}
        sx={{ mb: 2 }}
      />

      <Button variant="contained" fullWidth size="large"
        disabled={!text.trim() || loading} onClick={handleRoute}
        startIcon={loading ? <CircularProgress size={18} color="inherit" /> : null}
      >
        {loading ? "Routing..." : "Route Ticket"}
      </Button>

      {error && <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert>}

      {result && (
        <Paper elevation={2} sx={{ mt: 3, p: 3 }}>
          {/* Category + routing info */}
          <Grid container spacing={2} sx={{ mb: 2 }}>
            <Grid item xs={12} sm={4}>
              <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                <Chip
                  label={result.category.toUpperCase()}
                  color={CATEGORY_COLORS[result.category] || "default"}
                  sx={{ fontWeight: "bold" }}
                />
              </Box>
            </Grid>
            <Grid item xs={12} sm={4}>
              <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                <BusinessIcon fontSize="small" color="action" />
                <Typography variant="body2">{result.routing.department}</Typography>
              </Box>
            </Grid>
            <Grid item xs={12} sm={4}>
              <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                <PriorityHighIcon fontSize="small" color="action" />
                <Chip
                  label={`Priority: ${result.routing.priority}`}
                  color={PRIORITY_COLORS[result.routing.priority]}
                  size="small"
                />
                <AccessTimeIcon fontSize="small" color="action" />
                <Typography variant="body2">SLA: {result.routing.sla_hours}h</Typography>
              </Box>
            </Grid>
          </Grid>

          <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
            Model: <strong>{result.model_used}</strong> &nbsp;|&nbsp;
            Confidence: <strong>{(result.confidence * 100).toFixed(1)}%</strong>
          </Typography>

          <Divider sx={{ my: 2 }} />

          {/* Score bars for all categories */}
          <Typography variant="subtitle2" gutterBottom>Category Scores</Typography>
          {Object.entries(result.scores)
            .sort(([, a], [, b]) => b - a)
            .map(([cat, score]) => (
              <Box key={cat} sx={{ mb: 1 }}>
                <Box sx={{ display: "flex", justifyContent: "space-between", mb: 0.5 }}>
                  <Typography variant="body2" textTransform="capitalize">{cat}</Typography>
                  <Typography variant="body2">{(score * 100).toFixed(1)}%</Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={score * 100}
                  color={cat === result.category ? CATEGORY_COLORS[cat] || "primary" : "inherit"}
                  sx={{ height: 8, borderRadius: 4 }}
                />
              </Box>
            ))}
        </Paper>
      )}
    </Box>
  );
}
