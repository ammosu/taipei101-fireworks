"""Frame numbers of the edit, shared by picture and sound."""
import breakdown as B
LIVE,HOLD,EACH=72,24,32
CUTS=[LIVE+HOLD+i*EACH for i in range(4)]
MOVE=LIVE+HOLD+3*EACH+B.WIPE+4
TOTAL=MOVE+B.END
