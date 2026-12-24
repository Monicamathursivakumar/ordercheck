(() => {
  const toPaise = value => {
    const match = /^(-?)(\d+)(?:\.(\d{1,2}))?$/.exec(String(value).trim());
    if (!match) {
      throw new Error("Enter an amount with no more than two decimal places.");
    }
    const absolutePaise = BigInt(match[2]) * 100n + BigInt((match[3] || "").padEnd(2, "0") || "0");
    const paise = match[1] === "-" ? -absolutePaise : absolutePaise;
    const maxSafePaise = BigInt(Number.MAX_SAFE_INTEGER);
    if (paise > maxSafePaise || paise < -maxSafePaise) {
      throw new Error("Amount is too large.");
    }
    return Number(paise);
  };

  const groupIndian = digits => {
    if (digits.length <= 3) return digits;
    const groups = [digits.slice(-3)];
    digits = digits.slice(0, -3);
    while (digits.length) {
      groups.unshift(digits.slice(-2));
      digits = digits.slice(0, -2);
    }
    return groups.join(",");
  };

  const formatINR = value => {
    if (!Number.isSafeInteger(value)) throw new TypeError("Currency must be integer paise.");
    const paise = BigInt(value);
    const absolute = paise < 0n ? -paise : paise;
    const amount = absolute / 100n;
    const fraction = absolute % 100n;
    const formatted = `₹${groupIndian(amount.toString())}${fraction ? `.${fraction.toString().padStart(2, "0")}` : ""}`;
    return paise < 0n ? `-${formatted}` : formatted;
  };

  const formatINRCompact = value => {
    const rupees = BigInt(Math.round(value)) / 100n;
    const units = [[10000000n, "Cr"], [100000n, "L"], [1000n, "K"]];
    for (const [threshold, suffix] of units) {
      if (rupees >= threshold) {
        const tenths = (rupees * 10n) / threshold;
        const whole = tenths / 10n;
        const fraction = tenths % 10n;
        return `₹${whole}${fraction ? `.${fraction}` : ""}${suffix}`;
      }
    }
    return formatINR(Number(rupees * 100n));
  };

  window.OrderCheckCurrency = Object.freeze({
    parseRupeesToPaise: toPaise,
    formatPaise: formatINR,
    formatCompactPaise: formatINRCompact,
  });
})();
