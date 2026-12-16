import QtQuick
import "file:///home/omarchy/omarchy-power/shell/plugins/services/battery/BatteryModel.js" as Battery
import "file:///home/omarchy/omarchy-power/shell/plugins/panels/power/Model.js" as Power

Item {
  Component.onCompleted: {
    var rows = {}, previous = null
    for (var p of [[36000,80,false],[36060,79,false],[43560,76,true],[43620,76,true]]) {
      var now = {at:p[0],level:p[1],plugged:p[2],screenOn:true}
      rows = Battery.recordUsage(rows, previous, now, 90)
      previous = now
    }
    var chart = Power.usageChart(rows, previous.at)
    var answer = [chart.screen,chart.used,rows["43200"].plugged,chart.columns.length]
    console.log("MEASURED " + JSON.stringify(answer))
    Qt.callLater(Qt.quit)
  }
}
