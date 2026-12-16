package algo
import ("testing";"slices";"github.com/junegunn/fzf/src/util")

func TestStableAmbiguousAlignments(t *testing.T) {
    cases:=[]struct{text,pattern string; forward bool; want Result; pos []int}{
{"Baa-B-", "a--", true, Result{1,6,61}, []int{5,3,1}},
{"ACC__-", "c_-", false, Result{1,6,61}, []int{5,3,1}},
{"Abb__B", "b__", true, Result{2,5,64}, []int{4,3,2}},
{"_/_/bA", "_/a", false, Result{2,6,79}, []int{5,3,2}},
    }
    for _,tc:=range cases {
        t.Run(tc.text,func(t *testing.T) {
            chars:=util.ToChars([]byte(tc.text))
            for _,fill:=range []int16{0,1,4} {
                slab:=util.MakeSlab(2048,512)
                for k:=range slab.I16 { slab.I16[k]=fill }
                got,pos:=FuzzyMatchV2(false,false,tc.forward,&chars,[]rune(tc.pattern),true,slab)
                if got!=tc.want || pos==nil || !slices.Equal(*pos,tc.pos) {
                    t.Fatalf("history %d: got %+v %v, want %+v %v",fill,got,pos,tc.want,tc.pos)
                }
            }
        })
    }
}
