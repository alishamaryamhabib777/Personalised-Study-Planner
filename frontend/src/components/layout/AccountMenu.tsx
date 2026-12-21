"use client";

import Link from "next/link";
import { useSyncExternalStore } from "react";
import { currentUser, logout } from "@/lib/auth";

function subscribe(onChange: () => void): () => void {
  window.addEventListener("storage", onChange);
  return () => window.removeEventListener("storage", onChange);
}

/** The signed-in student's name and a Log out button, or a Log in link when nobody is signed in. */
export function AccountMenu() {
  // The name is read as a string so the snapshot stays stable between renders.
  const name = useSyncExternalStore(
    subscribe,
    () => currentUser()?.name ?? "",
    () => null,
  );

  if (name === null) return <div className="ui-account" />;

  if (!name) {
    return (
      <div className="ui-account">
        <Link href="/login" className="ui-account__login">
          Log in
        </Link>
      </div>
    );
  }

  return (
    <div className="ui-account">
      <span className="ui-account__name">{name}</span>
      <button
        type="button"
        className="ui-account__logout"
        onClick={() => {
          logout();
          window.location.assign("/login");
        }}
      >
        Log out
      </button>
    </div>
  );
}
