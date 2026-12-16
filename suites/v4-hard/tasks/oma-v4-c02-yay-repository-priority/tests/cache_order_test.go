package query
import "testing"

func TestMixedScoreHistory(t *testing.T) {
    // The same builder scores approximate and exact matches from every source.
    for _, first := range []float64{1, 0.6} {
        a := &abstractResults{separateSources:true, repoOrder:[]string{"z","mid","x","a"}, separateSourceCache:map[string]float64{}}
        for _, name := range []string{"a","aur","x","mid","z"} { a.separateSourceScore(name, first) }
        previous := a.separateSourceScore("aur",1)
        for _, name := range []string{"a","x","mid","z"} {
            rank := a.separateSourceScore(name,1)
            if rank <= previous || rank+1 <= a.separateSourceScore("z",0.999)+0.999 {
                t.Fatalf("warm order %v: source %q ranked %v after %v",first,name,rank,previous)
            }
            previous=rank
        }
        if a.separateSourceScore("unregistered",1) != a.separateSourceScore("aur",1) {
            t.Fatal("unregistered source received a sync-repository priority")
        }
        a.separateSources=false
        for _,name:=range a.repoOrder {
            if a.separateSourceScore(name,1)!=0 || a.separateSourceScore(name,0.6)!=0 { t.Fatal("mixed mode changed") }
        }
    }
}
