import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "봄날 현장관리",
  description: "봄날주방관리 현장 손익·보고",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="ko">
      <body>
        <header className="top">
          <Link href="/" className="brand">봄날 현장관리</Link>
        </header>
        <main className="wrap">{children}</main>
      </body>
    </html>
  );
}
