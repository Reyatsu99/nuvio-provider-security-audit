#!/usr/bin/env python3
"""Collect public Reddit RSS/JSON post metadata; no login, comments, or user profiles."""
import argparse,html,json,re,urllib.error,urllib.parse,urllib.request,xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/"config"/"research-sources.json"
OUT=ROOT/"latest"/"reddit"
UA="Mozilla/5.0 (compatible; NuvioResearchAudit/1.0; public feed reader)"
ATOM="{http://www.w3.org/2005/Atom}"
RESTRICTED_IN_NUVIO=("scraper","torrent","debrid","stream scraping","third-party provider","provider troubleshooting")
def request(url,accept):
 req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":accept})
 with urllib.request.urlopen(req,timeout=25) as response:return response.read()
def parse_rss(xml,subreddit):
 root=ET.fromstring(xml);entries=[]
 for entry in root.findall(ATOM+"entry"):
  link=entry.find(ATOM+"link");content=entry.findtext(ATOM+"content",default="")
  entries.append({"title":entry.findtext(ATOM+"title",default=""),"url":link.attrib.get("href") if link is not None else None,
   "updated":entry.findtext(ATOM+"updated",default=""),"summary":" ".join(content.split())[:1400],
   "subreddit":subreddit,"evidence_class":"community_report_unverified"})
 return entries
def parse_json(payload,subreddit):
 data=json.loads(payload.decode("utf-8"));children=data.get("data",{}).get("children",[]);entries=[]
 for child in children:
  post=child.get("data",{})
  entries.append({"title":post.get("title",""),"url":"https://www.reddit.com"+post.get("permalink",""),
   "updated":datetime.fromtimestamp(post.get("created_utc",0),timezone.utc).isoformat(),
   "summary":" ".join((post.get("selftext") or "").split())[:1400],
   "subreddit":subreddit,"evidence_class":"community_report_unverified"})
 return entries
def parse_bing_rss(xml,subreddit):
 root=ET.fromstring(xml);channel=root.find("channel");entries=[]
 if channel is None:return entries
 for item in channel.findall("item"):
  link=item.findtext("link",default="")
  if f"reddit.com/r/{subreddit.lower()}/" not in link.lower():continue
  description=item.findtext("description",default="")
  summary=html.unescape(re.sub(r"<[^>]+>"," ",description))
  entries.append({"title":item.findtext("title",default=""),"url":link,
   "updated":item.findtext("pubDate",default=""),"summary":" ".join(summary.split())[:1400],
   "subreddit":subreddit,"evidence_class":"community_report_unverified","retrieval_method":"search_indexed_reddit"})
 return entries
def collect(subreddit):
 query=f"site:reddit.com/r/{subreddit} Nuvio"
 bing_url="https://www.bing.com/search?"+urllib.parse.urlencode({"q":query,"format":"rss","count":"50"})
 attempts=[
  (f"https://www.reddit.com/r/{subreddit}/new/.rss?limit=50","application/atom+xml",parse_rss),
  (f"https://old.reddit.com/r/{subreddit}/new/.rss?limit=50","application/atom+xml",parse_rss),
  (f"https://www.reddit.com/r/{subreddit}/new.json?limit=50","application/json",parse_json),
  (bing_url,"application/rss+xml",lambda payload, sub: parse_bing_rss(payload,sub)),
 ]
 failures=[]
 for url,accept,parser in attempts:
  try:
   entries=parser(request(url,accept),subreddit)
   filtered=0
   if subreddit.lower()=="nuvio":
    kept=[]
    for item in entries:
     text=(item["title"]+" "+item["summary"]).lower()
     if any(term in text for term in RESTRICTED_IN_NUVIO):filtered+=1
     else:kept.append(item)
    entries=kept
   return {"subreddit":subreddit,"feed_url":url,"collected_at":datetime.now(timezone.utc).isoformat(),
    "entry_count":len(entries),"filtered_by_subreddit_policy":filtered,"entries":entries,"fallback_errors":failures}
  except Exception as exc:failures.append({"url":url,"error":str(exc)})
 raise RuntimeError(json.dumps(failures))
def main():
 parser=argparse.ArgumentParser();parser.add_argument("--config",type=Path,default=CONFIG);parser.add_argument("--output",type=Path,default=OUT);args=parser.parse_args()
 config=json.loads(args.config.read_text(encoding="utf-8"));args.output.mkdir(parents=True,exist_ok=True);results=[];errors=[]
 for feed in config.get("reddit_feeds",[]):
  sub=feed["subreddit"]
  try:
   result=collect(sub);results.append(result)
   (args.output/(sub+".json")).write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
  except Exception as exc:errors.append({"subreddit":sub,"error":str(exc)})
 combined={"collected_at":datetime.now(timezone.utc).isoformat(),
  "source_policy":"Public Reddit RSS/JSON or search-indexed post metadata only; no login, comments, author profiles, or private communities.",
  "subreddits":results,"errors":errors}
 (args.output/"index.json").write_text(json.dumps(combined,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 md=["# Reddit research digest","",f"Collected: {combined['collected_at']}","",
  "Manually curated current sources: [docs/reddit-community-research.md](../../docs/reddit-community-research.md).","",
  "> Community reports are unverified leads. Confirm technical claims against source code, official docs, or reproducible tests.",""]
 for result in results:
  md.extend([f"## r/{result['subreddit']}","",f"Posts collected: {result['entry_count']}; filtered by community policy: {result['filtered_by_subreddit_policy']}.",""])
  if not result["entries"]:md.append("_No matching public posts in the feed window._")
  for item in result["entries"]:
   md.append(f"- [{item['title']}]({item['url']}) — {item['updated']}")
   if item["summary"]:md.append(f"  - {item['summary']}")
  md.append("")
 if errors:
  md.extend(["## Feed errors",""]);md.extend(f"- r/{e['subreddit']}: {e['error']}" for e in errors)
 (args.output/"README.md").write_text("\n".join(md)+"\n",encoding="utf-8")
 print(json.dumps({"feeds_ok":len(results),"feed_errors":errors}))
if __name__=="__main__":main()
