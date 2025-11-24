from seleniumbase import SB

PROXY_HOST =  ["gw.dataimpulse.com:10000"] 
PROXY_USER =  "11de131690b3fdc7ba16__cr.in"
PROXY_PASS =  "57b6c7fc972dccb0"
with SB(test=True,
        headless=False,
         uc=True) as sb:
    sb.open("https://www.makemytrip.com/hotels/hotel-listing/?checkin=10312025&city=CTGOI&checkout=11012025&roomStayQualifier=2e0e&locusId=CTGOI&country=IN&locusType=city&searchText=Goa&regionNearByExp=3&rsc=1e2e0e")
    sb.sleep(77)  # Wait for the "AI Overview" result
    
   