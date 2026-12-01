import axios from 'axios'

const http = axios.create({
  baseURL: '/api',
  timeout: 120000,
})

export default http
