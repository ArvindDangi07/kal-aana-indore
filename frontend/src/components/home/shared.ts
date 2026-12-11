// What the home page's pieces share: the example questions, a quiet focus, and the office the story features.
import { Bike, MapPin, MessageSquareWarning, Plane } from "lucide-react";
import type { OfficeSummary } from "../../lib/api";

export const EXAMPLES = [
  { q: "Indore RTO ka phone number kya hai?", topic: "Indore RTO (MP-09)", icon: Bike },
  { q: "Collector office Indore se contact kaise karein?", topic: "Collectorate", icon: MapPin },
  { q: "District Registrar Indore phone number", topic: "Sub-Registrar", icon: MessageSquareWarning },
  { q: "Indore Passport Seva Kendra ka address kya hai?", topic: "Passport (PSK)", icon: Plane },
];

/** Focus without scrolling, and only where there's a real keyboard: on a phone it would pop the keyboard over the page. */
export function focusQuietly(el: HTMLElement | null) {
  if (el && matchMedia("(hover: hover) and (pointer: fine)").matches) el.focus({ preventScroll: true });
}

/** The office whose answer the globe folds into: one Maps shows no phone for, where Google's AI got it right. */
export const featured = (offices: OfficeSummary[]) =>
  offices.find((o) => o.maps === "no_phone" && o.ai === "own" && o.official) ?? offices.find((o) => o.official) ?? offices[0];
