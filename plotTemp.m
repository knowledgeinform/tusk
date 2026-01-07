function [] = plotTemp(data)
%     time = data.VarName1/60;
    temp = data.VarName3; 
    state = data.VarName2;
    target = data.VarName4;
    current = data.VarName5;
    voltage = data.VarName6;

    tiledlayout(3,1)

    ax1 = nexttile;
    plot(state)
    title('stability state')

    ax2 = nexttile;
    plot(temp)
    hold on
    plot(target)
    hold off
    title('temperature')

    ax3 = nexttile;
    plot(current)
    hold on
    plot(voltage)
    hold off 
    title('current and voltage')
    legend('current','voltage')

    linkaxes([ax1,ax2,ax3],'x')
    
end

