"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { API_BASE, SESSION_COOKIE, authenticatedFetch } from "@/lib/api";

async function post(path: string, data: object) {
  try {
    return await fetch(`${API_BASE}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
      cache: "no-store",
    });
  } catch {
    return null;
  }
}

async function createSession(email: string, password: string) {
  const response = await post("/auth/login", { email, password });

  if (!response?.ok) {
    redirect("/login?error=login");
  }

  const data = await response.json();

  (await cookies()).set(SESSION_COOKIE, data.access_token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: data.expires_in,
  });

  redirect("/");
}

export async function loginUser(formData: FormData) {
  await createSession(
    String(formData.get("email") ?? ""),
    String(formData.get("password") ?? "")
  );
}

export async function registerUser(formData: FormData) {
  const name = String(formData.get("name") ?? "");
  const email = String(formData.get("email") ?? "");
  const password = String(formData.get("password") ?? "");

  const response = await post("/auth/register", { name, email, password });

  if (!response?.ok) {
    redirect("/login?error=register");
  }

  await createSession(email, password);
}

export async function logoutUser() {
  try {
    await authenticatedFetch(`${API_BASE}/auth/logout`, {
      method: "POST",
    });
  } catch {
    // Clear the local cookie even when the backend is unavailable.
  }

  (await cookies()).delete(SESSION_COOKIE);
  redirect("/login");
}
