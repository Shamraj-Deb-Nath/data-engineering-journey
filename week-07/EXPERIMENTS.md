# Experiments

## Experiment 1: The same city twice (Dhaka)

My guess: 1212 row হবে, মোট আয় বাড়বে।

Real output:

    rows before: 1109
    rows after:  1609
    revenue before: 710036.5
    revenue after:  1026479.75

Why: Dhaka তালিকায় ২ বার ছিল, তাই Dhaka-র প্রতিটা order ২ বার এসেছে। কোম্পানি আসলে বেশি টাকা পায়নি, একই টাকা দুবার গোনা হয়েছে।

## Experiment 2: Forget one line

My guess: No manager লাইনটা না থাকলেও মোট আয় সমান থাকবে।

Real output:

    real total: 710036.5
    this total: 613191.25
    missing:    96845.25

Why: No manager লাইনটা না লেখায় ওই order-গুলো টেবিল থেকে হারিয়ে গেছে, তাই মোট আয় কমেছে। খালি ঘরে No manager লেখা দরকার, না হলে টাকা চুপচাপ বাদ পড়ে।

## Experiment 3: The wrong clock

My guess: মোট আয় বদলাবে, কিন্তু মাসের আয় বদলাবে না।

Real output:

    utc total:   710036.5
    dhaka total: 710036.5
    2026-10: utc 50039.50, dhaka 48220.25
    2026-11: utc 46373.50, dhaka 48192.75

    ORD309996
    UTC:   2026-10-31 19:55
    Dhaka: 2026-11-01 01:55

Why: Dhaka UTC থেকে ৬ ঘণ্টা এগিয়ে, তাই ORD309996 অক্টোবর থেকে নভেম্বরে চলে গেছে। মাসের আয় বদলেছে, কিন্তু মোট টাকা বদলায়নি।
