import "./globals.css";
import { Inter } from 'next/font/google';
import Script from 'next/script';
import Sidebar from './Sidebar';
import { WSProvider } from '../lib/WSContext';
import ConsoleFilter from './ConsoleFilter';

const inter = Inter({ subsets: ['latin'] });

export const metadata = {
  title: "IRIS - Intelligent Reliability & Insight System",
  description: "Real-time AI-powered maintenance wizard for industrial steel plants",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <head>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/html2pdf.js/0.10.1/html2pdf.bundle.min.js" async={false}></script>
      </head>
      <body className={inter.className} suppressHydrationWarning>
        <ConsoleFilter />
        <WSProvider>
          <div className="flex h-screen overflow-hidden">
            <Sidebar />
            <main className="flex-1 overflow-y-auto p-4 pt-16 md:pt-4 md:pl-0 relative z-10">
               {children}
            </main>
          </div>
        </WSProvider>
        <Script src="https://cdnjs.cloudflare.com/ajax/libs/html2pdf.js/0.10.1/html2pdf.bundle.min.js" strategy="afterInteractive" />
      </body>
    </html>
  );
}
