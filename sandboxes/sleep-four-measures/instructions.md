You are studying how lost sleep, and caffeine taken the next morning, change four measurements taken that morning. The people in this study are
invented: each one follows a fixed rule of their own, written for this task and modelled on published sleep
studies. What you learn here describes these rules and is not a fact about real people.

The four measurements are the lists `measures`: median reaction time in milliseconds, fasting glucose on waking
in millimoles per litre, grip strength in kilograms, and resting heart rate in beats per minute. The people are
the list `people`.

Find out, for each person, which of the four measurements a short night changes at all, in which direction, and
by how much, and what caffeine changes. Do not assume that every measurement responds, that the people respond
alike, or that a change you see after a short night with caffeine comes from the short night.

One experiment sets one night for one person: you name the person, how many hours they sleep, from the hours
the request format allows, where the longest is a full night, and whether they take caffeine the next morning
before the measurements. The report gives that person's four measurements that morning. Every measurement carries day-to-day noise, so the same request asked again is a
new night with different numbers, and it costs another experiment. You have {{budget}} experiments.

You must predict conditions you cannot set. The list `test_conditions` holds them: each gives the hours
slept, and "+caffeine" marks the ones with caffeine the next morning: {{settings.test_conditions}}. For each
person, each test condition and each measurement, give the change against that person's full night without
caffeine, in the measurement's own units. Give zero where you conclude that nothing changes.

You must also say, for each person and each measurement, whether lost sleep alone affects it. A measurement
counts as affected when its true change after a night with no sleep and no caffeine is larger than its
smallest change that counts. A change that caffeine causes does not make a measurement affected. The list
`smallest_change` gives that size for each measurement, in the order of `measures`:
{{settings.smallest_change}}.

A change that you report where there is none counts against you as much as a real change that you miss. In
your short account, say what you found, what you could not settle, and how sure you are.
