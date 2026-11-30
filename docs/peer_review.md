# Milestone 4 peer review

## My review of Kara's project

On November 29, 2026, I reviewed Kara Taylor's [main app PR #8](https://github.com/khoekstr/bsad6153-taylor/pull/8)
and [follow-up PR #9](https://github.com/khoekstr/bsad6153-taylor/pull/9).
I also tried Discover and Explore on her public website.

I posted my review as a Comment on PR #8:
[posted review](https://github.com/khoekstr/bsad6153-taylor/pull/8#pullrequestreview-6103559756).
Both PRs were already merged when I reviewed them.

## My judgment of the AI's first pass

| AI finding | My judgment | Why I accepted it |
|---|---|---|
| Search and filter values are bound as SQL parameters instead of being pasted into the query. | Valid | Visitors should be able to change search values without changing the SQL structure. |
| Failed queries and empty results show friendly messages without exposing internal database errors. | Valid | The user experience should not expose background details such as internal error information. |
| The freshness banner warns when a successful update cannot be confirmed or is more than four days old. It recalculates the timestamp's age when the page renders. | Valid | This meets the freshness criteria. |

The AI also noticed that the verification document did not record a deployed
write-denial result. I asked whether that test was required and whether my own
document recorded it. Part B requires it, but our own deployment check is also
pending at that point. We treated this as a remaining verification task before final submission,
not an overdue requirement or proof that Kara had never run the test. It was not
included in my posted review.

## Improvement I found while using the site

I found the topic options too varied to browse easily. Education and academia
appear in several topic names, so I had to scroll to find related topics. Explore
already has a Topic selector; my suggestion is to group specific topics under
broader subjects and make those same groups available in Worth reading next.
This observation came from my own visit, after the AI's first pass. The assistant
helped me word it, and I approved the wording before posting.

I also noticed that the purpose of the Discover and Explore controls was not
clear to me until I clicked them. The posted suggestion focuses on subject grouping.

## Strengths I may use in my own app

I told Kara that her PRs gave me useful ideas for my project:

- Check both the database login and active role against the expected reader role.
- Clarify the difference between the latest successful sync and the age and
  coverage of individual records.
- Add a repeatable write-denial test using the deployed app's credentials and
  record the actual result.

These are possible improvements to consider during deployment and verification,
not changes or tests I have already completed. My app already has role checks,
per-town refresh information, forecast labels, and coverage counts, so I will
compare those before adding anything. Kara's private notebook is outside my
weather app's scope.

## Feedback on my PR

Kara posted [her feedback on PR #9](https://github.com/W3av3r82/bsad6153-weaver/pull/9#issuecomment-7259485266).

| Feedback | My decision and action |
|---|---|
| Town and date values are safely passed as SQL parameters. | This confirms a strength; no code change needed. |
| Repeat the town name near hourly results. | I pointed out that the selector already names the town, then agreed that a heading directly above the tiles would make screenshots and scrolling clearer. The assistant added “Town · Hourly weather” before the hourly results. I confirmed the heading on the live site on November 30. I posted my response on November 30. |
| The freshness warning is confusing for past hunt dates. | On November 30, I agreed to keep historical dates available and clarify the banner. The assistant added a past-date notice explaining that the banner refers to live forecast retrieval, not the selected day’s age or accuracy. Observations and saved forecasts retain their source labels. I confirmed the past-date notice on the live site on November 30. I posted my response on November 30. |

Both suggested display changes are implemented. On November 30, I supplied
screenshots showing November 23 selected, the past-date notice, and the
Marquette · Hourly weather heading. The assistant transcribed that visual
evidence. The changes were published in commits `ef44434` (town heading) and
`f870817` (past-date notice). I approved and posted [my response to Kara](https://github.com/W3av3r82/bsad6153-weaver/pull/9#issuecomment-7294228527)
on November 30. It explains both changes and thanks her for the review.

## Links shared and review format

On November 29 I confirmed that I sent Kara my review links and live website.
My posted review is one combined GitHub review containing three accepted AI
findings, my independently found usability suggestion, and strengths I may use.
The assignment asks for at least three substantive comments; I should confirm
that this combined format meets that requirement before final submission.
