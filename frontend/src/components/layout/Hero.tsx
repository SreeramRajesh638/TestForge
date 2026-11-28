/* Large hero for the Generate page: centred headline above a glowing
 * orange horizon arc (.hero-arc in styles.css). Children go on the right
 * of the status row (run state, timer). */
import { m } from "framer-motion";
import type { ReactNode } from "react";
import { spring } from "../../motion/variants";

export function Hero({ badge, title, subtitle, status, children }: {
  badge: string; title: ReactNode; subtitle: string; status?: ReactNode; children?: ReactNode;
}) {
  return (
    <section className="relative -mx-4 mb-6 overflow-hidden px-4 pb-28 pt-10 text-center sm:-mx-7 sm:px-7 sm:pt-14">
      {status && <div className="absolute right-4 top-3 flex items-center gap-2 sm:right-7">{status}</div>}
      <m.span variants={{ hidden: { opacity: 0, y: 8 }, show: { opacity: 1, y: 0 } }}
        className="inline-block rounded-full border border-accent/35 bg-accent/10 px-3.5 py-1.5 text-[12.5px] font-medium text-accent-2">
        {badge}
      </m.span>
      <m.h1 variants={{ hidden: { opacity: 0, y: 14 }, show: { opacity: 1, y: 0, transition: spring.smooth } }}
        className="text-gradient mx-auto mt-5 max-w-3xl text-[38px] font-extrabold leading-[1.05] tracking-[-0.035em] sm:text-[56px]">
        {title}
      </m.h1>
      <m.p variants={{ hidden: { opacity: 0 }, show: { opacity: 1, transition: { delay: 0.1 } } }}
        className="mx-auto mt-4 max-w-xl text-[15.5px] leading-relaxed text-ink-2">
        {subtitle}
      </m.p>
      {children && (
        <m.div variants={{ hidden: { opacity: 0, y: 8 }, show: { opacity: 1, y: 0, transition: { delay: 0.15 } } }}
          className="mt-7 flex flex-wrap justify-center gap-3">
          {children}
        </m.div>
      )}
      <div aria-hidden className="hero-arc" />
    </section>
  );
}
