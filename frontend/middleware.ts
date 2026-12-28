import { NextResponse, type NextRequest } from "next/server";

/** Locale/direction + tenant hint headers. Auth itself is enforced by the
 *  API (session cookie); middleware never trusts client-supplied roles. */
export function middleware(request: NextRequest) {
  const locale = request.cookies.get("NEXT_LOCALE")?.value === "en" ? "en" : "ar";
  const response = NextResponse.next();
  response.headers.set("x-locale", locale);
  response.headers.set("x-dir", locale === "ar" ? "rtl" : "ltr");
  return response;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
