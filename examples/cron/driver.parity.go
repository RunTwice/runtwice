package cron_test

import (
	"fmt"
	cron "github.com/robfig/cron/v3"
	"os"
	"testing"
	"testing/synctest"
	"time"
)

func TestClockParity(t *testing.T) {
	probe := func(t *testing.T) {
		c := cron.New()
		calls := make(chan time.Time, 1)
		start := time.Now()
		main := c.Schedule(cron.Every(6*time.Minute), cron.FuncJob(func() { calls <- time.Now() }))
		other := c.Schedule(cron.Every(12*time.Minute), cron.FuncJob(func() {}))
		c.Start()
		defer c.Stop()
		next := c.Entry(main).Next
		if !c.Entry(other).Valid() || next.IsZero() {
			t.Fatal("not ready")
		}
		fmt.Printf("planned %.3f seconds\n", next.Sub(start).Seconds())
		time.Sleep(270 * time.Second)
		c.Remove(other)
		if c.Entry(other).Valid() || !c.Entry(main).Next.Equal(next) {
			t.Fatal("removal failed")
		}
		fmt.Printf("removed %.3f seconds\n", time.Since(start).Seconds())
		select {
		case fired := <-calls:
			fmt.Printf("observed %.3f seconds; lag %.3f seconds\n", fired.Sub(start).Seconds(), fired.Sub(next).Seconds())
		case <-time.After(380 * time.Second):
			t.Fatal("missing callback")
		}
	}
	if os.Getenv("REAL_CLOCK") == "yes" {
		probe(t)
	} else {
		synctest.Test(t, probe)
	}
}
