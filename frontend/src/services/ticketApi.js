import axios from "axios";

const api = axios.create({ baseURL: process.env.REACT_APP_API_URL });

export const routeTicket = (text) => api.post("/api/v1/route", { text });
export const routeBatch  = (tickets) => api.post("/api/v1/route/batch", { tickets });
