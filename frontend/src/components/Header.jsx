import { AppBar, Toolbar, Typography } from "@mui/material";
import SupportAgentIcon from "@mui/icons-material/SupportAgent";

export default function Header() {
  return (
    <AppBar position="static" color="primary">
      <Toolbar sx={{ gap: 1 }}>
        <SupportAgentIcon />
        <Typography variant="h6" fontWeight="bold">
          Customer Support Ticket Routing
        </Typography>
      </Toolbar>
    </AppBar>
  );
}
