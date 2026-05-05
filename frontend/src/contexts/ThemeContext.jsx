/** Theme context — Phase 4 */
import { createContext, useContext } from 'react'
export const ThemeContext = createContext(null)
export const useTheme = () => useContext(ThemeContext)
export function ThemeProvider({ children }) { return children }
