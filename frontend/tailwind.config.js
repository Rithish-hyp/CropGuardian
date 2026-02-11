/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                background: "#f8fafc", // Slate 50
                surface: "#ffffff",    // White
                primary: "#10b981",    // Emerald 500 (Matches the green shield)
                secondary: "#64748b",  // Slate 500
                danger: "#ef4444",     // Red 500
                success: "#22c55e",    // Green 500
                warning: "#eab308",    // Yellow 500
                border: "#e2e8f0",     // Slate 200
            },
            fontFamily: {
                sans: ['Inter', 'sans-serif'],
            },
            boxShadow: {
                'card': '0 4px 6px -1px rgb(0 0 0 / 0.05), 0 2px 4px -2px rgb(0 0 0 / 0.05)',
            }
        },
    },
    plugins: [],
}
