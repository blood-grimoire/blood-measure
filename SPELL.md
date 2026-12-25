# Blood Measure — the spell

**Status:** Cast

## Purpose

The spell measures a byte payload against a declared limit. The spell reports the byte count, the line count, and a digest. The spell names the first byte past the limit when the limit breaks. The spell teaches the client side of the COM-06 resource-limit gate: a receiver counts exactly, and stops at a known byte.

## Stance

- **Stance:** Jailed.
- **Declared capabilities:** `std.sys.Stdio` only.
- **Enforced restriction:** the Blood compiler enforces the capability jail. The spell declares no Fs, Env, or Net service, and `main` provides none, so the compiled binary cannot read files, read the environment, or open a socket. No other mechanism restricts this spell, and none is claimed.

## Protocol

The spell reads standard input as raw bytes. The first line declares the limit. Everything after the first newline is the payload.

- The limit line has the shape `LIMIT <max-bytes>`. One trailing carriage return is tolerated.
- The limit is a non-empty run of decimal digits that fits in u64.
- No newline in the input means the whole input is the limit line and the payload is empty.

A missing or malformed limit line earns one verdict: `MEASURE_ERROR`, exit 2.

## Formats

Within the limit:

```
MEASURED bytes=<b> lines=<l> fnv1a64=<d>
```

The exit code is 0.

Past the limit:

```
EXCEEDED limit=<max> at_byte=<max+1> bytes=<b> lines=<l> fnv1a64=<d>
```

The exit code is 1. `at_byte` is the first byte past the limit.

- Lines are the count of newline bytes, plus one when the payload is non-empty and does not end with a newline. An empty payload has 0 lines.
- The digest is FNV-1a 64 over the payload bytes. FNV-1a 64 uses offset basis 14695981039346656037 and prime 1099511628211, with wrapping arithmetic. The digest is a checksum. The digest is not a cryptographic hash.
- The counts and the digest cover the whole payload the spell was fed, even when the limit breaks early in it.

## Limits

The spell holds the whole input in memory. The spell measures records, not endless streams. A streaming host can stop at `at_byte`. The spell does not stream.

## Failure modes

- A malformed limit line is `MEASURE_ERROR`, exit 2. The spell never guesses a limit.
- A limit above u64 max is malformed. The spell says so instead of wrapping.

## Communion battery

This spell speaks to COM-06 (resource limits). This chapter marks no COM gate passed. The battery stands 0/12 until a dedicated qualification run.
