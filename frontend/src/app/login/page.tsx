"use client";

import { useState, type FormEvent } from "react";
import { Button, TextField } from "@/components/ui";
import "./login.css";
import { login, register } from "@/lib/auth";

/** Only paths inside this site, so a link cannot send the student elsewhere after login. */
function nextPath(): string {
  const next = new URLSearchParams(window.location.search).get("next") ?? "";
  const url = new URL(next || "/reading", window.location.origin);
  return url.origin === window.location.origin ? url.pathname + url.search : "/reading";
}

export default function LoginPage() {
  const [isNew, setIsNew] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const value = (name: string) => String(form.get(name) ?? "");
    setBusy(true);
    setError(null);
    try {
      if (isNew) await register(value("name"), value("email"), value("password"));
      else await login(value("email"), value("password"));
      window.location.assign(nextPath());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
      setBusy(false);
    }
  }

  return (
    <main className="login">
      <section className="login__brand">
        <span className="login__name">Fenzo IELTS</span>
        <p className="login__line">Reading, Listening, Writing and Speaking practice, with a study plan that changes after every attempt.</p>
        <div className="login__strip" aria-hidden="true">
          <span data-skill="reading" />
          <span data-skill="listening" />
          <span data-skill="writing" />
          <span data-skill="speaking" />
        </div>
      </section>
      <section className="login__form">
        <div className="login__box">
          <h1>{isNew ? "Create your account" : "Log in"}</h1>
          <form onSubmit={submit}>
            {isNew ? <TextField label="Name" name="name" autoComplete="name" maxLength={120} required /> : null}
            <TextField label="Email" name="email" type="email" autoComplete="email" required />
            <TextField
              label="Password"
              name="password"
              type="password"
              autoComplete={isNew ? "new-password" : "current-password"}
              minLength={isNew ? 8 : undefined}
              hint={isNew ? "At least 8 characters" : undefined}
              required
            />
            {error ? (
              <p role="alert" className="ui-field__error">
                {error}
              </p>
            ) : null}
            <div className="login__actions">
              <Button type="submit" size="lg" loading={busy}>
                {isNew ? "Create account" : "Log in"}
              </Button>
              <Button variant="ghost" onClick={() => setIsNew(!isNew)}>
                {isNew ? "I already have an account" : "Create an account"}
              </Button>
            </div>
          </form>
        </div>
      </section>
    </main>
  );
}
