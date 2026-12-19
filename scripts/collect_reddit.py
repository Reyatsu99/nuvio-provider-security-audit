#!/usr/bin/env python3
"""Collect public Reddit search RSS metadata; no login, comments, or user profiles."""
import argparse,json,urllib.error,urllib.parse,urllib.request,xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/"config"/"research-sources.json"
OUT=ROOT/"latest"/"reddit"
UA="NuvioResearchAudit/1.0 (public RSS research; GitHub Reyatsu99)"
ATOM="{http://www.w3.org/2005/Atom}"
def collect(subreddit,query):
 params=urllib.parse.urlencode({"q":query,"restrict_sr":"on","sort":"new","t":"month"})
 url=f"https://www.reddit.com/r/{subreddit}/search.rss?{params}"
 req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"application/atom+xml"})
 with urllib.request.urlopen(req,timeout=25) as response:xml=response.read()
 root=ET.fromstring(xml);entries=[]
 for entry in root.findall(ATOM+"entry"):
  link=entry.find(ATOM+"link");content=entry.findtext(ATOM+"content",default="")
  entries.append({"title":entry.findtext(ATOM+"title",default=""),"url":link.attrib.get("href") if link is not None else None,
   "updated":entry.findtext(ATOM+"updated",default=""),"summary":" ".join(content.split())[:1400],
   "subreddit":subreddit,"evidence_class":"community_report_unverified"})
 return {"subreddit":subreddit,"query":query,"feed_url":url,"collected_at":datetime.now(timezone.utc).isoformat(),
  "entry_count":len(entries),"entries":entries}
def main():
 parser=argparse.ArgumentParser();parser.add_argument("--config",type=Path,default=CONFIG);parser.add_argument("--output",type=Path,default=OUT);args=parser.parse_args()
 config=json.loads(args.config.read_text(encoding="utf-8"));args.output.mkdir(parents=True,exist_ok=True);results=[];errors=[]
 for feed in config.get("reddit_feeds",[]):
  sub=feed["subreddit"]
  try:
   result=collect(sub,feed["query"]);results.append(result)
   (args.output/(sub+".json")).write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
  except (urllib.error.URLError,TimeoutError,OSError,ET.ParseError) as exc:errors.append({"subreddit":sub,"error":str(exc)})
 combined={"collected_at":datetime.now(timezone.utc).isoformat(),
  "source_policy":"Public RSS metadata only; no Reddit login, comments, profiles, or private communities.","subreddits":results,"errors":errors}
 (args.output/"index.json").write_text(json.dumps(combined,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 md=["# Reddit research digest","",f"Collected: {combined['collected_at']}","",
  "> Community reports are unverified leads. Confirm technical claims against source code, official docs, or reproducible tests.",""]
 for result in results:
  md.extend([f"## r/{result['subreddit']}",""])
  if not result["entries"]:md.append("_No matching posts in the current RSS result._")
  for item in result["entries"]:
   md.append(f"- [{item['title']}]({item['url']}) — {item['updated']}")
   if item["summary"]:md.append(f"  - {item['summary']}")
  md.append("")
 if errors:
  md.extend(["## Feed errors",""]);md.extend(f"- r/{e['subreddit']}: {e['error']}" for e in errors)
 (args.output/"README.md").write_text("\n".join(md)+"\n",encoding="utf-8")
 print(json.dumps({"feeds_ok":len(results),"feed_errors":errors}))
if __name__=="__main__":main()
