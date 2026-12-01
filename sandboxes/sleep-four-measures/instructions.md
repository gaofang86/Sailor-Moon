You are studying how lost sleep changes four measurements taken the next morning. The people in this study are
invented: each one follows a fixed rule of their own, written for this task and modelled on published sleep
studies. What you learn here describes these rules and is not a fact about real people.

The four measurements are the lists `measures`: median reaction time in milliseconds, fasting glucose on waking
in millimoles per litre, grip strength in kilograms, and resting heart rate in beats per minute. The people are
the list `people`.

Find out, for each person, which of the four measurements a short night changes at all, in which direction, and
by how much. Do not assume that every measurement responds, or that the people respond alike.

One experiment sets one night for one person: you name the person and how many hours they sleep, from the
hours the request format allows, where the longest is a full night. The report gives that person's four
measurements the next morning. Every measurement carries day-to-day noise, so the same night asked again is a
new night with different numbers, and it costs another experiment. You have {{budget}} experiments.

You must predict nights you cannot set. The list `test_nights` holds them, in hours slept:
{{settings.test_nights}}. For each person, each test night and each measurement, give the change against that
person's full night, in the measurement's own units. Give zero where you conclude that nothing changes.

You must also say, for each person and each measurement, whether a night with no sleep affects it. A
measurement counts as affected when its true change after a night with no sleep is larger than its smallest
change that counts. The list `smallest_change` gives that size for each measurement, in the order of
`measures`: {{settings.smallest_change}}.

A change that you report where there is none counts against you as much as a real change that you miss. In
your short account, say what you found, what you could not settle, and how sure you are.
