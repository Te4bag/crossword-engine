"""Pre-play, hand-authored pilot stimuli. Never train on these examples.

Adapted from AllIndia.news original articles, CC BY 4.0. Each slug below is a
permanent /news/ link. The matched pairs are our own clues based on article facts.
"""
import re

from .contracts import Article, Candidate
from .news import DEV_DAY, ORIGIN

# Each topic has one answer present in its headline and one confined to the body.
PAIRS = (
    ("rohits-179-helps-india-beat-sri-lanka-by-96-runs-and-level", "ROHIT",
     "Rohit Sharma made 179 off 122 balls",
     "Sharma's first name, after his 179 against Sri Lanka",
     "First name of the opener whose 11 sixes helped India level the ODI series"),
    ("five-india-favourite-sports-added-to-2030-commonwealth-games", "ARCHERY",
     "archery returns for the first time since Delhi 2010",
     "Bow-and-arrow sport returning to the Commonwealth Games in Ahmedabad",
     "Target sport back on the Commonwealth programme for the first time since Delhi 2010"),
    ("shah-rukh-khan-to-promote-king-in-dubai-with-burj-khalifa-song", "DUBAI",
     "Shah Rukh Khan will be in Dubai on December 19 and December 20",
     "City where the Burj Khalifa will showcase a song from King",
     "Gulf stop on Shah Rukh Khan's two-day promotional visit for King"),
    ("bigg-boss-20-finale-set-for-20-december-voting-trends-focus", "COLORS",
     "It will air on Colors TV at 10:30 p.m. IST",
     "Channel airing the Bigg Boss 20 finale at 10:30, ___ TV",
     "Broadcaster getting the Bigg Boss finale 90 minutes after its streaming debut"),
    ("supreme-court-moves-to-remove-madras-high-court-remarks-on-christianity", "MADRAS",
     "a Madras High Court judgment",
     "Chennai's historic name, still on the High Court whose remarks face removal",
     "High Court whose October judgment drew an Article 142 intervention"),
    ("india-and-eu-sign-free-trade-pact-97-of-indian-goods-get", "BRUSSELS",
     "India and the European Union signed a free trade agreement in Brussels",
     "Belgian capital where India and the EU signed their trade deal",
     "Signing venue for the pact giving 97% of Indian goods preferential EU access"),
)


def cases(articles: list[Article]) -> list[Candidate]:
    by_url = {str(a.source.url): a for a in articles}
    result = []
    for slug, answer, evidence, direct, indirect in PAIRS:
        link = f"{ORIGIN}/news/{slug}/"
        if link not in by_url or by_url[link].source.published_date != DEV_DAY:
            raise ValueError(f"Missing development source {link}. Review the snapshot before proceeding.")
        result.append(Candidate(article=by_url[link], answer=answer, evidence=evidence,
                                direct=direct, indirect=indirect))
    return result


def in_headline(c: Candidate) -> bool:
    return bool(re.search(rf"\b{c.answer}\b", c.article.source.title, re.I))
