import { createTheme } from '@mui/material/styles'

export default createTheme({
  palette: {
    primary: { main: '#12355b' },
    secondary: { main: '#00838f' },
    background: { default: '#f4f6f8' },
  },
  shape: { borderRadius: 10 },
  typography: {
    fontFamily: 'Inter, Roboto, "Helvetica Neue", Arial, sans-serif',
    button: { textTransform: 'none', fontWeight: 600 },
  },
})
