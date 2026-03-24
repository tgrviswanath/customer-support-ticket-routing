import React, { useState } from "react";
import { Container, Box, Tabs, Tab } from "@mui/material";
import Header from "./components/Header";
import SingleRoutePage from "./pages/SingleRoutePage";
import BatchRoutePage from "./pages/BatchRoutePage";

export default function App() {
  const [tab, setTab] = useState(0);
  return (
    <>
      <Header />
      <Container maxWidth="lg" sx={{ py: 4 }}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 3 }}>
          <Tab label="Single Ticket" />
          <Tab label="Batch Routing" />
        </Tabs>
        <Box>{tab === 0 ? <SingleRoutePage /> : <BatchRoutePage />}</Box>
      </Container>
    </>
  );
}
