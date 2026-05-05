/** Axios instance with auth interceptors — Phase 4 */
import axios from 'axios'
const client = axios.create({ baseURL: import.meta.env.VITE_API_URL || '/api' })
export default client
